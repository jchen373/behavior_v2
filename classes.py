from datetime import datetime
from libcamera import controls
from picamera2 import Picamera2, Preview
from helpers import *
from pin_assignment import *
import json
import numpy as np
import os
import random
import RPi.GPIO as GPIO
import time


GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
water_pulse_time = 0.19


class blockLengthError(Exception):
    pass


class headStatusError(Exception):
    pass


class lickStatusError(Exception):
    pass


class Camera:

    def __init__(self):
        self.picam2 = Picamera2()
        preview_config = self.picam2.create_preview_configuration(main={"size": (1280, 720)})
        self.picam2.configure(preview_config)
        self.camera_on = False
        self.frames_taken = int(0)
    
    def on(self):
        self.picam2.start(show_preview=True)  # may use self.picam2.start_preview(Preview.QTGL)
        self.picam2.set_controls({"AfMode":controls.AfModeEnum.Continuous})
        self.camera_on = True

    def configure_picture(self, picture_folder, mouse_name):
        picture_config = self.picam2.create_still_configuration(
            main={
                "size": (1920, 1080),  # up to 60 fps
                "format": "YUV420"  # minimizes file size
                },
            buffer_count=1
        )
        self.picam2.configure(picture_config)
        self.picam2.set_controls({"ExposureTime": 50000, "AnalogueGain": 1.5})

        session_time = datetime.now()
        session_datetime = session_time.strftime("%Y%m%d%H%M%S")
        self.path_save_picture = os.path.join(picture_folder, mouse_name, session_datetime)
        if not os.path.exists(self.path_save_picture):
            os.makedirs(self.path_save_picture)
            print(f"Created path: {self.path_save_picture}")
    
    def take_pucture(self):
        picture_timestamp = time.time()
        self.picam2.capture_file(f"{self.path_save_picture} + '/' + {picture_timestamp}.jpg")
        self.frames_taken += 1

    def off(self):
        self.picam2.stop_preview()
        self.camera_on = False

    def shutdown(self):
        if self.camera_on:
            self.off()
        self.picam2.stop()
        print(f"\n{self.frames_taken} frames have been saved to {self.path_save_picture}")


class Port:

    instances = []

    def __init__(self, session, name, port_parameters):
        self.session = session
        self.name = name
        self.type = port_parameters['type']
        self.available = port_parameters['availability']
        self.cumulative = port_parameters['cumulative']
        self.delay = port_parameters['delay']
        self.volume = port_parameters['volume']
        self.flicker_tolerance = port_parameters['flicker_tolerance']
        self.pdf_type = port_parameters['pdf_type']
        self.parameters = port_parameters
        Port.instances.append(self)

        # GPIO Pins
        self.buzzer_pin = 5
        [self.led_pin, self.head_pin, self.lick_pin, self.reward_pin] = port_parameters['pins']
        GPIO.setup(self.buzzer_pin, GPIO.OUT)
        GPIO.setup(self.led_pin, GPIO.OUT)
        GPIO.output(self.led_pin, GPIO.LOW)
        GPIO.setup(self.reward_pin, GPIO.OUT)
        GPIO.setup(self.head_pin, GPIO.IN)
        GPIO.setup(self.lick_pin, GPIO.IN)

        # Sensor Status
        self.head_status = GPIO.input(self.head_pin)
        self.lick_status = GPIO.input(self.lick_pin)
        self.buzzer_status = False
        self.led_status = False

        # Within-trial Variables
        self.occupied = False
        self.trial_started = False
        self.trial_complete = False
        self.last_entry_time = float(0)
        self.last_exit_time = float(0)
        self.availability_onset = float(0)
        self.occupancy_onset = float(0)

        # Reward-related Variables
        self.reward_available = False
        self.reward_present = False
        self.reward_delivery = False
        self.reward_message_printed = False
        self.reward_time = float(0)
        self.n_rewards = 0

    # Housekeeping
    def buzzer_on(self, duration=0.2):
        pwm = GPIO.PWM(self.buzzer_pin, 16000)
        pwm.start(50)
        time.sleep(duration)
        pwm.stop()

    def led_on(self):
        GPIO.output(self.led_pin, GPIO.HIGH)
        self.led_status = True

    def led_off(self):
        GPIO.output(self.led_pin, GPIO.LOW)
        self.led_status = False

    def led_update(self):
        if self.available and self.led_status:
            self.led_off()
        if not self.available and not self.led_status:
            self.led_on()

    def head_status_update(self):
        self.head_status_change = GPIO.input(self.head_pin) - self.head_status
        self.head_status += self.head_status_change
        if self.head_status > 1 or self.head_status < 0:
            raise headStatusError(f'Current head status is registered as {self.head_status}')
        if self.head_status_change == 1:
            self.last_entry_time = time.time()
            log(self.session, self, 4, 1)
        elif self.head_status_change == -1:
            self.last_exit_time = time.time()
            log(self.session, self, 4, -1)

    def lick_status_update(self):
        self.lick_status_change = GPIO.input(self.lick_pin) - self.lick_status
        self.lick_status += self.lick_status_change
        if self.lick_status > 1 or self.lick_status < 0:
            raise lickStatusError(f'Current lick status is registered as {self.lick_status}')
        if self.lick_status_change == 1:
            log(self.session, self, 5, 1, p=False)
        elif self.lick_status_change == -1:
            log(self.session, self, 5, -1, p=False)

    def reward_reset(self):
        if self.reward_delivery and self.reward_time + water_pulse_time < time.time():
            GPIO.output(self.reward_pin, GPIO.HIGH)
            self.reward_delivery = False
            self.reward_message_printed = False

    def housekeeping(self):
        self.reward_reset()
        self.led_update()
        self.head_status_update()
        self.lick_status_update()

    # Behavioral Events
    def start_availability(self):
        if self.type == 'offer':
            self.buzzer_on()
        self.available = True
        self.availability_onset = time.time()
        if self.type == 'wait':  # keeps track of trial count
            self.session.n_wait_avail += 1
            self.session.available_time = self.availability_onset
        log(self.session, self, 10, 1)

    def end_availability(self):
        self.available = False
        log(self.session, self, 10, -1)

    def update_availability(self):
        if self.type == 'offer' and self.session.offer_time is not None:  # for all the trials where offer port would be switching availability
            if not self.available and self.session.trial_on and time.time() > self.session.trial_start_time + self.session.offer_time:
                self.start_availability()
                self.reward_delivery = False  # resets to keep track of one reward per trial
            if self.available and not self.session.trial_on:  # animal obtained wait reward
                self.end_availability()
                self.reward_available = False
        if self.type == 'wait':
            if not self.available and not self.session.trial_on and not self.occupied:  # start of every trial
                self.start_availability()
            if self.available:
                if self.occupied and not self.session.trial_on:  # reward at the wait port
                    self.end_availability()
                if not self.occupied and self.session.trial_on:  # premature leave (whether to obtain reward at the offer port, or mistaken)
                    self.end_availability()
                    # Check if offer is available
                    for port in self.session.ports:
                        if port.type == 'offer':
                            if port.available:  # assumes a choice of the offer
                                pass
                            else:  # leaves too early, needs to start a new trial
                                self.session.trial_on = False
                                self.session.offer_assignment_rewarded = False
    
    def start_occupancy(self):
        self.occupied = True
        self.occupancy_onset = time.time()
        self.session.n_occupancy += 1
        self.session.occupied_time = self.occupancy_onset
        log(self.session, self, 11, 1)

    def end_occupancy(self):
        self.occupied = False
        log(self.session, self, 11, -1)
    
    def update_occupancy(self):
        if self.head_status_change == 1:
            if not self.occupied:
                clearance = True
                for port in self.session.ports:
                    if port is not self and port.occupied:
                        clearance = False
                        print(f'Warning: Failed to start {self.type} port occupancy due to other port being occupied.')
                if clearance:
                    self.start_occupancy()
                    # Additional collateral to update trial_start_time and draw offer_time
                    if self.type == 'wait' and self.available:  # first entry/occupancy given outer conditionals
                        self.session.trial_on = True
                        self.session.trial_start_time = time.time()
                        if self.session.offer_assignment_rewarded:  # if last offer time has led to a reward (completed)
                            self.session.offer_time = self.session.offer_distribution.assign_offer_time(self.session.offer_pdf_type)
                        log(self.session, self, 12, self.session.offer_time)
        if self.head_status == 0 and self.last_exit_time + self.flicker_tolerance < time.time() and self.occupied:
            self.end_occupancy()

    # Reward
    def check_reward(self):
        if self.available and self.session.trial_on:  # assumes occupancy_onset != 0
            if self.type == 'wait' and time.time() > self.occupancy_onset + self.delay:
                self.reward_available = True
            elif self.type == 'offer' and not self.reward_delivery:
                self.reward_available = True
        if self.reward_available:
            if not self.reward_message_printed: 
                log(self.session, self, 6, 1)
                self.reward_message_printed = True
            if self.head_status == 1:
                self.deliver_reward()
                self.session.trial_on = False
    
    def deliver_reward(self):
        GPIO.output(self.reward_pin, GPIO.LOW)
        self.reward_available = False
        self.reward_delivery = True
        self.reward_present = True
        self.reward_time = time.time()
        log(self.session, self, 7, None)
        self.n_rewards = self.n_rewards + 1
        self.session.offer_assignment_rewarded = True  # mark this offer time as rewarded and animal will be granted a new offer time

    def check_consumption(self):
        if self.reward_present and self.lick_status == 1:
            log(self.session, self, 8, None)
            self.reward_present = False
            self.session.trial_on = False

    # Shell
    def portchecks(self):
        self.update_availability()
        self.update_occupancy()
        self.check_reward()
        self.check_consumption()
        if self.session.timeout_abort:
            self.session.check_timeout()



class Session:

    def __init__(self, mouse, weight, cohort, rig, path_save_file, session_parameters, port_parameters_list, total_time=45, timeout_abort=False, timeout_tolerance=60, view=True, record=False):
        self.mouse = mouse
        self.weight = weight
        self.cohort = cohort
        self.rig = rig
        self.path_save_file = path_save_file

        # Extract Session Parameters
        self.session_type_code = session_parameters['stage']
        self.is_blocked = session_parameters['block']
        self.offer_wait_frequency = session_parameters['offer_wait_frequency']
        self.audio_cue_on = session_parameters['audio']
        self.visual_cue_on = session_parameters['visual']
        self.allow_false_entry = session_parameters['allow_false_entry']

        self.port_parameters_list = port_parameters_list
        self.total_time = total_time
        self.timeout_abort = timeout_abort
        self.aborted = False
        self.timeout_tolerance = timeout_tolerance
        self.view = view
        self.record = record
        if view:
            self.camera = Camera()
        self.start_time = None

        # Additional Variables
        self.smooth_finish = False
        self.halted = False 
        self.n_wait_avail = -1
        self.available_time = np.NAN
        self.n_occupancy = -1
        self.occupied_time = np.NAN
        self.trial_on = False  # True when animal enters available wait port, False when consumes reward / leaves too early
        self.trial_start_time = np.NAN  # for timer purpose
        self.offer_assignment_rewarded = True  # to keep track of each offer assignment (so that animals cannot keep drawing new offer times); initialize to True for the first trial

        # File Set-ups
        self.init_time = datetime.now()
        self.init_datetime = self.init_time.strftime("%Y%m%d%H%M%S")
        self.init_timestamp = time.time()
        self.meta_filename = (self.init_datetime + '_' + self.mouse + '.json')
        self.event_filename = (self.init_datetime + '_' + self.mouse + '.csv')
        os.chdir(self.path_save_file)
        cwd = os.getcwd()
        if not os.path.exists(cwd + '/' + self.cohort):
            os.makedirs(self.cohort)
        os.chdir(self.cohort)
        os.system('sudo touch ' + self.meta_filename)
        os.system('sudo chmod o+w ' + self.meta_filename)
        os.system('sudo touch ' + self.event_filename)
        os.system('sudo chmod o+w ' + self.event_filename)
        self.f_event = open(self.event_filename, 'w')
        event_header = 'session_time,n_wait_avail,availability_time,n_occupancy,occupancy_time,port_name,port_availability,value,key'
        self.f_event.write('\n\n' + event_header + '\n')

        # Establish Ports
        self.ports = []
        for port in range(len(port_parameters_list)):
            self.ports.append(Port(self, port + 1, port_parameters_list[port]))
        print(str(len(self.ports)) + ' ports initialized')

        # Write Meta-data and Event Log Header
        meta_content = {
            'mouse': self.mouse,
            'weight': self.weight,
            'cohort': self.cohort,
            'date': self.init_datetime[0:8], 
            'time': self.init_datetime[8:12],
            'session_length': self.total_time,
            'rig': self.rig
        }
        for i in range(len(self.ports)):
            meta_content[f'port{i+1}'] = self.ports[i].parameters
        with open(self.meta_filename, 'w') as json_file:
            json.dump(meta_content, json_file, indent=4)


    def start(self):
        self.start_time = time.time()
        log(self, None, 0, 1, additional=False)
        if self.view:
            self.camera.on()
        if self.record:
            picture_folder = str('/home/' + self.rig + '/Desktop/picture')
            self.camera.configure_picture(picture_folder, self.mouse)
        for port in self.ports:
            if port.available:
                port.start_availability()
            if port.head_status == 1:
                port.start_occupancy

    def end(self):
        log(self, None, 0, -1, additional=False)
        session_rewarded = float(0)
        if self.view:
            self.camera.shutdown()
        for port in self.ports:
            port.led_off()
            session_rewarded += port.n_rewards * port.volume
            print(f'\n{port.n_rewards} rewards has been granted at the {port.type} port during this session,')
        print(f'which is {session_rewarded}-uL water in total.')

        if self.halted:
            print('\n' + 'Session ended due to keyboard interruption.')
        elif self.smooth_finish:
            print('\n' + 'Good job! Session completed.')
        else:
            print('\n' + 'Session ended due to an error.')
        
        self.f.close()

    def check_timeout(self):
        for port in self.ports:
            if port.last_exit_time > 0:
                self.aborted = True
            if port.occupied or time.time() < port.last_exit_time + self.timeout_tolerance:
                self.aborted = False
        if self.aborted:
            print('\n' + 'Timeout. Session ended.')
            self.end()

    def run_session(self):
        try:
            self.start()
            run(self, self.start_time, self.total_time, self.ports)
            self.smooth_finish = True
        except KeyboardInterrupt:
            self.halted = True
        finally:
            if not self.aborted:
                self.end()
                GPIO.cleanup()
