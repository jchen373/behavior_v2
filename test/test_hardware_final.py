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

        # Ensure the window is on top and focused
        self.root.lift()
        self.root.attributes('-topmost', True)
        self.root.focus_force()

        # Basic key bindings to choose tests
        self.root.bind('<KeyPress-l>', self.test_led)
        self.root.bind('<KeyPress-s>', self.test_sensor)
        self.root.bind('<KeyPress-p>', self.test_pump)

        # GPIO setup
        self.setup_gpio()

    def setup_gpio(self):
        """Set up GPIO pins."""
        # LED pins
        self.led_pins = [
            pinLeft['LEDs'][0], pinLeft['LEDs'][1], 
            pinCenter['LEDs'][0],pinCenter['LEDs'][1], 
            pinRight['LEDs'][0], pinRight['LEDs'][1]
        ]

        # Sensor pins
        self.sensor_pins = [
            (pinLeft['head'], "L Head"), (pinLeft['lick'], "L Lick"),
            (pinCenter['head'], "C Head"), (pinCenter['lick'], "C Lick"),
            (pinRight['head'], "R Head"), (pinRight['lick'], "R Lick")
        ]

        # Pump pins
        self.pump_pin_L_p2 = pinLeft['reward']
        self.pump_pin_R_p1 = pinRight['reward_blocked'][0]
        self.pump_pin_R_p2 = pinRight['reward_blocked'][1]
        self.pump_pin_R_p3 = pinRight['reward_blocked'][2]

        # All input and output pins
        all_input_pin = [pin for pin, _ in self.sensor_pins]
        all_output_pin = self.led_pins + [self.pump_pin_L_p2, self.pump_pin_R_p1, self.pump_pin_R_p2, self.pump_pin_R_p3]

        # GPIO setup
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        GPIO.setup(all_input_pin, GPIO.IN)
        GPIO.setup(all_output_pin, GPIO.OUT)
        GPIO.output(self.led_pins, GPIO.LOW)  # Start with LEDs off

        self.sensor_detection_active = False  # To track whether detection is active
        self.sensor_status = {label: 0 for _, label in self.sensor_pins}  # Initial sensor status

    def test_led(self, event=None):
        """Test method to control LEDs."""
        print("Press [D] for demo LED sequence;\nPress [L], [C], and [R] to control corresponding port's LEDs.")
        self.root.bind('<KeyPress-d>', self.led_demo)
        self.root.bind('<KeyPress-l>', lambda event: self.control_leds(pinLeft['LEDs'], GPIO.HIGH))
        self.root.bind('<KeyRelease-l>', lambda event: self.control_leds(pinLeft['LEDs'], GPIO.LOW))
        self.root.bind('<KeyPress-c>', lambda event: self.control_leds(pinCenter['LEDs'], GPIO.HIGH))
        self.root.bind('<KeyRelease-c>', lambda event: self.control_leds(pinCenter['LEDs'], GPIO.LOW))
        self.root.bind('<KeyPress-r>', lambda event: self.control_leds(pinRight['LEDs'], GPIO.HIGH))
        self.root.bind('<KeyRelease-r>', lambda event: self.control_leds(pinRight['LEDs'], GPIO.LOW))

    def led_demo(self, event=None):
        """Demo method for LED sequence."""
        print("Performing LED demo...")
        for pin in self.led_pins:
            GPIO.output(pin, GPIO.HIGH)
            time.sleep(0.5)
            GPIO.output(pin, GPIO.LOW)
            time.sleep(0.5)
        print("LED demo finished.")

    def control_leds(self, pins, state):
        """Controls the LEDs by setting the given pins to the specified state."""
        GPIO.output(pins, state)

    def test_sensor(self, event=None):
        """Toggles sensor detection on and off."""
        if not self.sensor_detection_active:
            print("Starting sensor detection. Press [S] again to stop.")
            self.sensor_detection_active = True
            self.root.after(10, self.poll_sensors)  # Start polling with a 10ms interval
        else:
            print("Sensor detection stopped.")
            self.sensor_detection_active = False

    def poll_sensors(self):
        """Polls the sensors for status changes."""
        if not self.sensor_detection_active:
            return  # Exit polling if detection is no longer active

        for pin, label in self.sensor_pins:
            current_status = GPIO.input(pin)
            if current_status != self.sensor_status[label]:
                self.handle_sensor_change(label, current_status)
                self.sensor_status[label] = current_status

        self.root.after(10, self.poll_sensors)  # Continue polling

    def handle_sensor_change(self, label, status):
        """Handles the sensor status change."""
        if status == 1:
            print(f"{label} +++")
        elif status == 0:
            print(f"{label} ---")

    def test_pump(self, event=None):
        """Test method to control pumps."""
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
        self.sensor_detection_active = False  # Stop sensor polling
        GPIO.cleanup()

root = tk.Tk()
test = Test(root)
root.protocol("WM_DELETE_WINDOW", lambda: (test.cleanup(), root.destroy()))
root.mainloop()
