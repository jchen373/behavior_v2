import os
import RPi.GPIO as GPIO
import sys
import time
import tkinter as tk

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from infrastructure.pin_assignment import *

class Test:

    def __init__(self, root):
        self.root = root
        self.root.title("Hardware Tests")

        # Instruction message
        instruction = tk.Message(root, text="Press [L] -> LEDs.\nPress [S] -> sensors.\nPress [P] -> pumps.", width=300)
        instruction.pack(padx=20, pady=20)

        # Ensure window is focused and on top
        self.root.lift()
        self.root.attributes('-topmost', True)
        self.root.focus_force()

        self.root.bind('<Key>', self.choose_test)

        # Pin Assignment
        self.led_pins = [
            pinLeft['LEDs'][0], pinLeft['LEDs'][1], pinLeft['LEDs'][2],
            pinRight['LEDs'][0], pinRight['LEDs'][1], pinRight['LEDs'][2]
        ]

        self.sensor_pins = [
            (pinLeft['head'], "L Head"), (pinLeft['lick'], "L Lick"),
            (pinCenter['head'], "C Head"), (pinCenter['lick'], "C Lick"),
            (pinRight['head'], "R Head"), (pinRight['lick'], "R Lick")
        ]

        self.pump_pin_L_p2 = pinLeft['reward']
        self.pump_pin_R_p1 = pinRight['reward_blocked'][0]
        self.pump_pin_R_p2 = pinRight['reward_blocked'][1]
        self.pump_pin_R_p3 = pinRight['reward_blocked'][2]

        # Pin Set-ups
        all_input_pin = [pin for pin, _ in self.sensor_pins]
        all_output_pin = self.led_pins + [self.pump_pin_L_p2, self.pump_pin_R_p1, self.pump_pin_R_p2, self.pump_pin_R_p3]

        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        GPIO.setup(all_input_pin, GPIO.IN)
        GPIO.setup(all_output_pin, GPIO.OUT)
        GPIO.output(self.led_pins[:2], GPIO.LOW)
        GPIO.output(self.led_pins[2:], GPIO.HIGH)

        self.sensor_detection_active = False  # To track whether detection is active

    def choose_test(self, event):
        """Chooses which test to perform once you boot up the test window."""
        if event.char == 'L':
            self.test_led()
        elif event.char == 'S':
            self.test_sensor()
        elif event.char == 'P':
            self.test_pump()

    # LEDs
    def test_led(self):
        print("Press [D] for demo LED sequence (left >> right);\nPress [L] to control left LEDs; [R] for right LEDs.")
        
        self.root.bind('<d>', self.led_demo)
        self.root.bind('<KeyPress-l>', lambda event: self.control_leds(pinLeft['LEDs'], GPIO.HIGH))
        self.root.bind('<KeyRelease-l>', lambda event: self.control_leds(pinLeft['LEDs'], GPIO.LOW))
        self.root.bind('<KeyPress-r>', lambda event: self.control_leds(pinRight['LEDs'], GPIO.HIGH))
        self.root.bind('<KeyRelease-r>', lambda event: self.control_leds(pinRight['LEDs'], GPIO.LOW))

    def led_demo(self, event=None):
        for pin in self.led_pins:
            GPIO.output(pin, GPIO.HIGH)
            time.sleep(0.5)
            GPIO.output(pin, GPIO.LOW)
            time.sleep(0.5)

    def control_leds(self, pins, state):
        """Controls the LEDs by setting the given pins to the specified state."""
        GPIO.output(pins, state)

    # Sensors
    def test_sensor(self):
        """Toggles sensor detection on and off."""
        if not self.sensor_detection_active:
            print("Starting sensor detection. Press [S] again to stop.")
            self.toggle_detection(True)
        else:
            print("Stopping sensor detection.")
            self.toggle_detection(False)

    def toggle_detection(self, activate):
        """Starts or stops sensor detection based on the 'activate' flag."""
        if activate:
            for pin, _ in self.sensor_pins:
                GPIO.add_event_detect(pin, GPIO.FALLING, callback=self.detect_beam_break, bouncetime=200)
        else:
            for pin, _ in self.sensor_pins:
                GPIO.remove_event_detect(pin)
        self.sensor_detection_active = activate

    def detect_beam_break(self, channel):
        """Callback function to handle beam break detection."""
        label = next((label for pin, label in self.sensor_pins if pin == channel), None)
        if label:
            print(f"Detected: {label}")

    # Pumps
    def test_pump(self):
        print("Press [0] -> Pump L P2\nPress [1] -> Pump R P1\nPress [2] -> Pump R P2\nPress [3] -> Pump R P3")

        pump_controls = {
            '0': self.pump_pin_L_p2,
            '1': self.pump_pin_R_p1,
            '2': self.pump_pin_R_p2,
            '3': self.pump_pin_R_p3
        }

        for key, pin in pump_controls.items():
            self.root.bind(f'<KeyPress-{key}>', lambda event, p=pin: self.control_pump(p, GPIO.LOW))
            self.root.bind(f'<KeyRelease-{key}>', lambda event, p=pin: self.control_pump(p, GPIO.HIGH))

    def control_pump(self, pin, state):
        """Controls the pump by setting the given pin to the specified state."""
        GPIO.output(pin, state)

    # Clean-up
    def cleanup(self):
        self.toggle_detection(False)
        GPIO.cleanup()


root = tk.Tk()
test = Test(root)
root.protocol("WM_DELETE_WINDOW", lambda: (test.cleanup(), root.destroy()))
root.mainloop()
