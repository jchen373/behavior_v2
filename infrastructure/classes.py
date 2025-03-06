from datetime import datetime
from libcamera import controls
from picamera2 import Picamera2, Preview
from .helpers import *
from .pin_assignment import *
import json
import numpy as np
import os
import random
import RPi.GPIO as GPIO
import time


GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
water_pulse_time = 0.22


class blockLengthError(Exception):
    pass


class headStatusError(Exception):
    pass


class lickStatusError(Exception):
    pass


class Block:
    ''' for session_type = 11; instances are created under Session.set_new_trial()? '''

    instances = []

    def __init__(self, wait_volume, block_length, block_order):
        self.wait_volume = wait_volume
        self.block_length = block_length
        self.block_order = block_order
        self.start_time = None
        self.end_time = None


class Camera:

    def __init__(self, picture_folder, mouse_name, record=False):
        self.picam2 = Picamera2()
        preview_config = self.picam2.create_preview_configuration(main={"size": (1280, 1280)})
        self.picam2.configure(preview_config)
        self.camera_on = False
        self.frames_taken = int(0)

        session_time = datetime.now()
        session_datetime = session_time.strftime("%Y%m%d%H%M%S")
        
        self.record = record
        if self.record:
            self.path_save_picture = os.path.join(picture_folder, mouse_name, session_datetime)
            if not os.path.exists(self.path_save_picture):
                os.makedirs(self.path_save_picture)
                print(f"Created path: {self.path_save_picture}")
    
    def on(self):
        self.picam2.start(show_preview=True)
        self.picam2.set_controls({"AfMode":controls.AfModeEnum.Continuous})
        self.camera_on = True

    def configure_picture(self):
        picture_config = self.picam2.create_still_configuration(
            main={
                "size": (1920, 1080),  # up to 60 fps
                "format": "YUV420"  # minimizes file size
                },
            buffer_count=1
        )
        self.picam2.configure(picture_config)
        self.picam2.set_controls({"ExposureTime": 50000, "AnalogueGain": 1.5})
    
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
        if self.record:
            print(f"\n{self.frames_taken} frames have been saved to {self.path_save_picture}")


class Port:

    instances = []

    def __init__(self, session, index, port_parameters):
        self.session = session
        self.index = index  # may be legacy
        self.type = port_parameters['type']
        self.available = port_parameters['availability']
        self.delay_mode = port_parameters['delay_mode']
        self.flicker_tolerance = port_parameters['flicker_tolerance']
        self.volume = port_parameters['volume']
        self.parameters = port_parameters
        Port.instances.append(self)

        # GPIO Pins
        if self.type == 'Center':
            self.head_pin = pinCenter['head']
            self.lick_pin = pinCenter['lick']
            self.led_pin = pinCenter['LEDs']
            self.reward_pin = pinCenter['reward']  # None
        elif self.type == 'Offer':
            self.head_pin = pinLeft['head']
            self.lick_pin = pinLeft['lick']
            self.led_pin = pinLeft['LEDs']
            self.cue_pin = pinLeft['cue']  # Center Left LED
            self.reward_pin = pinLeft['reward']
        elif self.type == 'Wait':
            self.head_pin = pinRight['head']
            self.lick_pin = pinRight['lick']
            self.led_pin = pinRight['LEDs']
            self.cue_pin = pinRight['cue']  # Center Right LED
            if self.session.is_blocked:
                self.all_reward_pin = pinRight['reward_blocked']
                for i in range(len(self.all_reward_pin)):
                    self.volume_reward_pin[self.volume[i]] = self.all_reward_pin[i]  # binds each volume to a reward pin
            else:
                self.reward_pin = pinRight['reward']

        try:
            GPIO.setup(self.head_pin, GPIO.IN)
            GPIO.setup(self.lick_pin, GPIO.IN)
            GPIO.setup(self.led_pin, GPIO.OUT)
            GPIO.output(self.led_pin, GPIO.LOW)
            if self.type in ('Offer', 'Wait'):
                GPIO.setup(self.reward_pin, GPIO.OUT)
                GPIO.output(self.reward_pin, GPIO.HIGH)
        except ValueError:
            print(f"Please double-check for pins...\n    Port: {self.type}\n    Head: {self.head_pin}\n    Lick: {self.lick_pin}\n    LEDs: {self.led_pin}\n    Pump: {self.reward_pin}")

        # Port Status
        self.head_status = GPIO.input(self.head_pin)
        self.lick_status = GPIO.input(self.lick_pin)
        self.led_status = False
        self.cue_status = False
        self.session.sound_status = False

        # Reward-related Variables; self.reward_available deleted, since self.available now equals reward
        self.reward_present = False
        self.reward_delivered = False
        self.reward_message_printed = False
        self.reward_time = float(0)
        self.n_rewards = 0

        # Within-trial Variables
        self.occupied = False
        self.trial_started = False
        self.trial_complete = False
        self.last_entry_time = float(0)
        self.last_exit_time = float(0)
        self.availability_onset = float(0)
        self.occupancy_onset = float(0)

    # Housekeeping
    def buzzer_status_update(self):
        if not self.session.trial_on and not self.session.sound_status:
            self.session.pwm.start(50)
            log(self.session, None, 3, 1)
            self.session.sound_status = True
        if self.session.trial_on and self.session.sound_status:
            self.session.pwm.stop()
            log(self.session, None, 3, -1)
            self.session.sound_status = False

    def led_on(self):
        GPIO.output(self.led_pin, GPIO.HIGH)
        self.led_status = True
        log(self.session, self, 4, 1, p=False)

    def led_off(self):
        GPIO.output(self.led_pin, GPIO.LOW)
        self.led_status = False
        log(self.session, self, 4, -1, p=False)

    def led_status_update(self):
        if not self.led_status and self.available and not self.occupied:
            self.led_on()
        if self.led_status:
            if self.occupied or not self.available:
                self.led_off()

    def cue_on(self):
        """ for non-Center only """
        GPIO.output(self.cue_pin, GPIO.HIGH)
        self.cue_status = True
        log(self.session, self, 4, 2, p=False)

    def cue_off(self):
        """ for non-Center only """
        GPIO.output(self.cue_pin, GPIO.LOW)
        self.cue_status = False
        log(self.session, self, 4, -2, p=False)
    
    def cue_status_update(self):
        """ for non-Center only -- controls Center Port cue """
        if self.type in ('Offer', 'Wait'):
            if not self.session.trial_on and self.cue_status:  # resets cue at the end of each trial
                self.cue_off()
            else:
                if self.available and not self.cue_status:
                    self.cue_on()
                if not self.available and self.cue_status:
                    self.cue_off()
 
    def head_status_update(self):
        self.head_status_change = GPIO.input(self.head_pin) - self.head_status
        self.head_status += self.head_status_change
        if self.head_status > 1 or self.head_status < 0:
            raise headStatusError(f'Current head status is registered as {self.head_status}')
        if self.head_status_change == 1:
            self.last_entry_time = time.time()
            log(self.session, self, 5, 1)
        elif self.head_status_change == -1:
            self.last_exit_time = time.time()
            log(self.session, self, 5, -1)

    def lick_status_update(self):
        self.lick_status_change = GPIO.input(self.lick_pin) - self.lick_status
        self.lick_status += self.lick_status_change
        if self.lick_status > 1 or self.lick_status < 0:
            raise lickStatusError(f'Current lick status is registered as {self.lick_status}')
        if self.lick_status_change == 1:
            log(self.session, self, 6, 1, p=False)
        elif self.lick_status_change == -1:
            log(self.session, self, 6, -1, p=False)

    def reward_reset(self):
        if self.reward_delivered and self.reward_time + water_pulse_time < time.time():
            GPIO.output(self.reward_pin, GPIO.HIGH)
            self.reward_message_printed = False

    def housekeeping(self):
        if self.session.session_type_code != '00':
            self.buzzer_status_update()
        self.led_status_update()
        self.cue_status_update()  # should always come after led_status_update() to overwrite led_off()
        self.head_status_update()
        self.lick_status_update()
        if self.type in ('Offer', 'Wait'):
            self.reward_reset()

    # Behavioral Events 
    def start_availability(self):
        self.available = True
        self.availability_onset = time.time()
        if self.type == 'Center':
            self.session.n_trial += 1
            self.session.available_time = self.availability_onset
        elif self.type in ('Offer', 'Wait'):
            # Resets some reward variables
            self.reward_message_printed = False
            self.reward_delivered = False
        log(self.session, self, 11, 1)

    def end_availability(self):
        self.available = False
        log(self.session, self, 11, -1)

    def update_availability(self):
        if self.type == 'Center':
            # Starts a fresh trial (requires not occupied)
            if not self.available and not self.session.trial_on and not self.occupied:
                self.start_availability()
                self.session.center_port = True  # added center_port variable to prevent Wait to be available when mouse left for Offer
            if self.available and self.session.trial_on and not self.occupied:
                # Regardless of the timing
                self.end_availability()
                self.session.center_port = False
                # Specific to premature leaves
                if not self.session.reward_available_somewhere:
                    self.session.trial_on = False  # forced restart of a trial
                    print('------------TRIAL INACTIVE------------')
        if self.type == 'Offer':
            # New offer becomes available
            if not self.available and self.session.trial_on and self.session.center_port and self.session.offer_reward:
                if time.time() >= self.session.trial_start_time + self.session.offer_time:
                    self.start_availability()
            # Mouse consumes the Offer / Offer expires when trial ends
            if (self.available and self.reward_delivered and not self.reward_present) or (self.available and not self.session.trial_on):
                self.end_availability()
        if self.type == 'Wait':
            # Wait ends when timer hits
            if not self.available and self.session.trial_on and self.session.center_port and self.session.wait_reward:
                if time.time() >= self.session.trial_start_time + self.session.wait_time:
                    self.start_availability()
            # Mouse consumes the Wait reward / Wait reward expires when trial ends
            if (self.available and self.reward_delivered and not self.reward_present) or (self.available and not self.session.trial_on):
                self.end_availability()
    
    def start_occupancy(self):
        self.occupied = True
        self.occupancy_onset = time.time()
        self.session.n_occupancy += 1
        self.session.occupied_time = self.occupancy_onset
        log(self.session, self, 12, 1)

    def end_occupancy(self):
        self.occupied = False
        log(self.session, self, 12, -1)
    
    def update_occupancy(self):
        if self.head_status_change == 1:
            if not self.occupied:
                clearance = True
                for port in self.session.ports:
                    if port is not self and port.occupied:
                        clearance = False
                        print(f'Warning: Failed to start {self.type} port occupancy due to {port.type} port being occupied.')
                if clearance:
                    self.start_occupancy()
                    # Additional collateral to update trial information -- should prevent Offer/Wait from being available before trial is on
                    if self.type == 'Center' and self.available and self.head_status_change == 1:  # first entry of a trial
                        self.session.trial_on = True
                        print('------------TRIAL ACTIVE------------')
                        self.session.trial_start_time = time.time()
        if self.head_status == 0 and self.last_exit_time + self.flicker_tolerance < time.time() and self.occupied:
            self.end_occupancy()

    # Reward
    def check_reward(self):
        if self.session.trial_on and self.available and not self.reward_delivered and self.type in ('Offer', 'Wait'):
            self.session.reward_available_somewhere = True
            if not self.reward_message_printed: 
                log(self.session, self, 7, 1)
                self.reward_message_printed = True
            if self.occupied:  # hoping to avoid the weird LED flipping (?)
                self.deliver_reward()
    
    def deliver_reward(self):
        try:
            GPIO.output(self.reward_pin, GPIO.LOW)
        except RuntimeError:
            print(f"Something is wrong...\nPort: {self.type}\nPump: {self.reward_pin}")
        log(self.session, self, 8, self.volume)
        self.reward_delivered = True
        self.reward_present = True
        self.reward_time = time.time()
        self.n_rewards = self.n_rewards + 1
        # Logs mouse's decision to Session
        self.session.last_decision = self.type

    def check_consumption(self):
        if self.reward_present and self.lick_status == 1:
            log(self.session, self, 9, None)
            self.reward_present = False
            self.session.trial_on = False
            self.session.reward_available_somewhere = False
            print('------------TRIAL INACTIVE------------')
            # Whenever a trial ends, draw a new trial (replaces the offer_assignment_rewarded variable)
            self.session.offer_reward, self.session.offer_time, self.session.wait_reward, self.session.wait_time = self.session.set_next_trial()

    # Shell
    def portchecks(self):
        self.update_availability()
        self.update_occupancy()
        self.check_reward()
        self.check_consumption()
        if self.session.timeout_abort:
            self.session.check_timeout()


class Session:

    def __init__(self, mouse, weight, cohort, rig, path_save_file, session_parameters, port_parameters_list, total_time=45, timeout_abort=False, timeout_tolerance=60, view=False, record=False):
        self.mouse = mouse
        self.weight = weight
        self.cohort = cohort
        self.rig = rig
        self.path_save_file = path_save_file
        self.path_save_picture = path_save_file + "/videos"

        # Extract Session Parameters
        self.session_type_code = session_parameters['stage']
        self.is_blocked = session_parameters['block']
        self.offer_wait_frequency = session_parameters['offer_wait_frequency']
        self.delay_max = session_parameters['delay_max']
        self.audio_cue_on = session_parameters['audio']
        self.visual_cue_on = session_parameters['visual']
        self.allow_false_entry = session_parameters['allow_false_entry']
        self.session_parameters = session_parameters

        self.port_parameters_list = port_parameters_list
        self.total_time = total_time
        self.timeout_abort = timeout_abort
        self.aborted = False
        self.timeout_tolerance = timeout_tolerance
        self.view = view
        self.record = record
        if view:
            self.camera = Camera(self.path_save_picture, self.mouse, record=record)
        self.start_time = None
        self.available_time = None

        # Initializes Reward Availability and Time
        self.offer_reward = False
        self.offer_time = np.NAN
        self.wait_reward = False
        self.wait_time = np.NAN

        # Additional Housekeeping Variables
        self.smooth_finish = False
        self.halted = False 
        self.n_trial = -1  # +1 whenever Center becomes available -- updated in Port.start_availability()
        self.since_trial_on = np.NAN
        self.n_occupancy = -1
        self.occupied_time = np.NAN
        self.sound_status = None  # initialized under Port class
        self.trial_on = False  # turns on: mouse enters Center, turns off: mouse gets rewarded / aborts a trial
        self.center_port = False  # similar to trial_on but distinguishes Wait Port control from Offer Port (stops Wait Port timer when mouse leaves after Offer available)
        self.trial_start_time = np.NAN  # for timer purpose
        self.reward_available_somewhere = False  # to keep track of correct/incorrect exits

        # Offer Time Assignment for Session Type 11
        if self.session_type_code == '11':
            self.initial_offer_time = random.uniform(0, self.delay_max)
            self.last_offer_time = None
            self.last_decision = None  # updates whenever the mouse gets rewarded
            self.min_inc = min(session_parameters['increment_range'])
            self.max_inc = max(session_parameters['increment_range'])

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
        event_header = 'session_time,n_trial,availability_time,n_occupancy,occupancy_time,port_name,port_availability,value,key'
        self.f_event.write('\n\n' + event_header + '\n')

        # Establish Ports -- Port features become available!
        self.ports = []
        for port in range(len(port_parameters_list)):
            self.ports.append(Port(self, port + 1, port_parameters_list[port]))
        print(f"\nSuccessfully initialize {str(len(self.ports))} ports.\n")

        # Create PWM -> buzzer binds to the Session
        self.buzzer_pin = pinGlobal['sound']
        GPIO.setup(self.buzzer_pin, GPIO.OUT)
        self.pwm = GPIO.PWM(self.buzzer_pin, 5000)

        # Write Meta-data and Event Log Header
        meta_content = {
            "mouse": self.mouse,
            "weight": self.weight,
            "cohort": self.cohort,
            "date": self.init_datetime[0:8], 
            "time": self.init_datetime[8:12],
            "session_type": self.session_type_code,
            "session_length": self.total_time,
            "session_specs": self.session_parameters,  # may not be necessary
            "rig": self.rig
        }
        for i in range(len(self.ports)):
            meta_content[f"port{i+1}"] = self.ports[i].parameters
        with open(self.meta_filename, 'w') as json_file:
            json.dump(meta_content, json_file, indent=4)

        # Draws for the First Trial -- at last -- to make sure all variables are properly set
        self.offer_reward, self.offer_time, self.wait_reward, self.wait_time = self.set_next_trial()


    def start(self):

        self.start_time = time.time()
        log(self, None, 0, 1, additional=False)

        if self.is_blocked:
            self.blocks = []
            
            for port_parameters in self.port_parameters_list:
                if port_parameters['type'] == 'Wait':
                    list_wait_volumes = port_parameters['volume']
            self.shuffled_wait_volumes = list_wait_volumes[:]
            random.shuffle(self.shuffled_wait_volumes)
            self.n_blocks = len(self.shuffled_wait_volumes)
            self.block_length = self.total_time / self.n_blocks
            
            if not isinstance(self.block_length, int):
                raise blockLengthError
            
            # Shuffle volumes before updating Wait reward_pin
            for block_index in range(len(self.shuffled_wait_volumes)):
                self.blocks.append(Block(self.shuffled_wait_volumes[block_index], self.block_length, block_index + 1))
            
            # Move into the First Block
            self.block_n = 0  # for block progression purpose
            self.current_block = self.blocks[self.block_n]
            self.current_block.start_time = time.time()
            self.current_block.end_time = self.current_block.start_time + self.block_length * 60
            self.wait_volume = self.current_block.wait_volume  # binds the block volume back to the Session object for potential Port reference
            for port in self.ports:
                if port.type == 'Wait':
                    port.reward_pin = port.volume_reward_pin[self.wait_volume]  # updates reward pin

            # Add Block Order to Meta-data File
            try:
                with open(self.meta_filename, 'r') as json_file:
                    meta_content = json.load(json_file)
            except FileNotFoundError:
                print('(!) Meta-data file not found.')
            meta_content["n_blocks"] = self.n_blocks
            meta_content["blocked_wait_volume"] = self.shuffled_wait_volumes
            with open(self.meta_filename, 'w') as json_file:
                json.dump(meta_content, json_file, indent=4)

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


    def set_next_trial(self):
        ''' doesn't actually start the trial, but randomizes and draws all specs needed
            do not use - if trial was aborted - will lead to a rabbit hole of re-assigning offer times '''
        if self.session_type_code in ('00', '01'):  # cue association stage, random port becomes available, no delay
            trial_type = random.choice(["Offer", "Wait"])  # assumes 50/50 chance
            if trial_type == "Offer":
                offer_availability = True
                wait_availability = False
                offer_time = 0
                wait_time = None
            elif trial_type == "Wait":
                offer_availability = False
                wait_availability = True
                offer_time = None
                wait_time = 0
        if self.session_type_code == '05':  # delay introduction stage, random port becomes available, random delay (up to 5)
            trial_type = random.choice(["Offer", "Wait"])  # assumes 50/50 chance
            if trial_type == "Offer":
                offer_availability = True
                wait_availability = False
                try:
                    offer_time = random.uniform(0.9 * self.delay_max, self.delay_max)
                except TypeError:
                    print(f'Something is wrong...\nMax Delay: {self.delay_max}')
                wait_time = None
            elif trial_type == "Wait":
                offer_availability = False
                wait_availability = True
                offer_time = None
                try:
                    wait_time = random.uniform(0.9 * self.delay_max, self.delay_max)
                except TypeError:
                    print(f'Something is wrong...\nMax Delay: {self.delay_max}')
        if self.session_type_code == '10':  # task structure sets in place, wait delay -> max
            if random.uniform(0, 1) < self.offer_wait_frequency[0]:  # if Offer on
                offer_availability = True
                offer_time = random.uniform(0, self.delay_max)
            else:
                offer_availability = False
                offer_time = None
            if random.uniform(0, 1) < self.offer_wait_frequency[1]:  # if Wait on
                wait_availability = True
                wait_time = self.delay_max
            else:
                wait_availability = False
                wait_time = None
        if self.session_type_code == '11':  # full task, offer time becomes systematically assigned
            if random.uniform(0, 1) > self.offer_wait_frequency[0]:  # if Offer on
                offer_availability = True
                if self.last_offer_time is None:  # first trial where offer time is needed
                    offer_time = self.initial_offer_time
                else:  # re-assign offer time based on last_decision -- updated in Port.deliver_reward()
                    if self.last_decision == 'Offer':
                        offer_time = self.last_offer_time + random.uniform(self.min_inc, self.max_inc)
                    elif self.last_decision == 'Wait':
                        offer_time = self.last_offer_time - random.uniform(self.min_inc, self.max_inc)
                self.last_offer_time = offer_time  # readily updates the last_offer_time
            else:
                offer_availability = False
                offer_time = None
            if random.uniform(0, 1) > self.offer_wait_frequency[1]:  # if Wait on
                wait_availability = True
                wait_time = self.delay_max
            else:
                wait_availability = False
                wait_time = None
        # Check for a New Block
        if self.is_blocked and time.time() > self.current_block.end_time:
            self.block_n += 1
            if self.block_n < len(self.blocks):  # takes care of the edge case of the last block
                self.current_block = self.blocks[self.block_n]
                self.current_block.start_time = time.time()
                self.current_block.end_time = self.current_block.start_time + self.block_length * 60
                self.wait_volume = self.current_block.wait_volume
                for port in self.ports:
                    if port.type == 'Wait':
                        port.reward_pin = port.volume_reward_pin[self.wait_volume]  # updates reward pin
            else:
                print('(!) Reaching the end of block instances... Session should end soon.')
        compressed_trial_info = json.dumps([offer_availability, offer_time, wait_availability, wait_time])  # use "my_list = json.loads(serialized_list)" to deserialize
        log(self, None, 2, compressed_trial_info, additional=False)
        return offer_availability, offer_time, wait_availability, wait_time


    def end(self):
        log(self, None, 0, -1, additional=False)
        session_rewarded = float(0)
        print(f'\n********Number of Rewards********')
        for port in self.ports:
            port.led_off()
            if port.type in ('Offer', 'Wait'):
                session_rewarded += port.n_rewards * port.volume
                print(f'{port.type} Port: {port.n_rewards}')
        print(f'Total Water: {session_rewarded}-uL')

        if self.view:
            self.camera.shutdown()

        if self.halted:
            print('\n(!) Session ended due to keyboard interruption.')
        elif self.smooth_finish:
            pass
        else:
            print('\n(!) Session ended due to an error.')
        
        self.f_event.close()
        send_slack_message("this message will not be shown")

    def check_timeout(self):
        for port in self.ports:
            if port.last_exit_time > 0:
                self.aborted = True
            if port.occupied or time.time() < port.last_exit_time + self.timeout_tolerance:
                self.aborted = False
        if self.aborted:
            print('\n(!) Session ended due to a timeout.')
            self.end()

    def run_session(self):
        try:
            self.start()
            run(self)
            self.smooth_finish = True
        except KeyboardInterrupt:
            self.halted = True
        finally:
            if not self.aborted:
                self.end()
            GPIO.cleanup()
