# Syringe Pump Calibration

# Jiayi Chen
# Last edit: 2023-12-06
# Version: 1.0.0
# Description: Standalone pump calibration script running on raspberry pi

import RPi.GPIO as GPIO
import time

# Set up # of total steps
total_steps = 1000
p3_size = 200  # REMEMBER TO CHANGE
triggers = int(total_steps / p3_size) # p3 (pin = 20) is the one in use

# Set up the GPIO mode
GPIO.setmode(GPIO.BCM)

# Set up the pin number for the pump control
pump_pin = [4, 27]  # calibrate 2 pumps at once
interval = 0.64 # should be more than 2x of the t shown on teensyview

# Set up the pin as an output
GPIO.setup(pump_pin, GPIO.OUT)

for each_pump in pump_pin:
	for _ in range(triggers):
		GPIO.output(each_pump, GPIO.HIGH)
		time.sleep(interval / 2)
		GPIO.output(each_pump, GPIO.LOW)
		time.sleep(interval / 2)

GPIO.cleanup()
