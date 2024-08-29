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
        self.led_pins = [
            pinLeft['LEDs'][0], pinLeft['LEDs'][1], pinLeft['LEDs'][2],
            pinRight['LEDs'][0], pinRight['LEDs'][1], pinRight['LEDs'][2]
        ]
        
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        GPIO.setup(self.led_pins, GPIO.OUT)
        GPIO.output(self.led_pins, GPIO.LOW)  # Start with LEDs off

    def test_led(self, event=None):
        """Test method to control LEDs."""
        print("LED test triggered")
        self.root.bind('<KeyPress-d>', self.led_demo)
        self.root.bind('<KeyPress-l>', lambda event: self.control_leds(pinLeft['LEDs'], GPIO.HIGH))
        self.root.bind('<KeyRelease-l>', lambda event: self.control_leds(pinLeft['LEDs'], GPIO.LOW))
        self.root.bind('<KeyPress-r>', lambda event: self.control_leds(pinRight['LEDs'], GPIO.HIGH))
        self.root.bind('<KeyRelease-r>', lambda event: self.control_leds(pinRight['LEDs'], GPIO.LOW))

    def led_demo(self, event=None):
        """Demo method for LED sequence."""
        print("LED demo triggered")
        for pin in self.led_pins:
            GPIO.output(pin, GPIO.HIGH)
            time.sleep(0.5)
            GPIO.output(pin, GPIO.LOW)
            time.sleep(0.5)

    def control_leds(self, pins, state):
        """Controls the LEDs by setting the given pins to the specified state."""
        GPIO.output(pins, state)

    def test_sensor(self, event=None):
        """Test method to confirm sensor test initiation."""
        print("Sensor test triggered")

    def test_pump(self, event=None):
        """Test method to confirm pump test initiation."""
        print("Pump test triggered")

    # Clean-up
    def cleanup(self):
        GPIO.cleanup()

root = tk.Tk()
test = Test(root)
root.protocol("WM_DELETE_WINDOW", lambda: (test.cleanup(), root.destroy()))
root.mainloop()
