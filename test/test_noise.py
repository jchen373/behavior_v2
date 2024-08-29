import random
import time
import RPi.GPIO as GPIO


class Buzzer:

    def __init__(self):
        self.buzzer_pin = 5
        self.head_pin = 19  # old version's Offer Port head sensor -> should be bound to new Center Port obj.
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(self.head_pin, GPIO.IN)
        GPIO.setup(self.buzzer_pin, GPIO.OUT)
        self.head_status = GPIO.input(self.head_pin)
        self.pwm = GPIO.PWM(self.buzzer_pin, 1000)
        self.pwm.start(50)
        self.noise_should_stop = False
        
    def head_status_update(self):
        self.head_status_change = GPIO.input(self.head_pin) - self.head_status
        self.head_status += self.head_status_change
    
    def check_noise_off(self):
        self.head_status_update()
        if self.head_status == 1:
            self.pwm.stop()

    def noise_loop(self):
        while not self.noise_should_stop:
            freq = random.randint(1000, 5000)  # Random frequency between 1 kHz and 5 kHz
            self.pwm.ChangeFrequency(freq)
            time.sleep(0.01)  # should be fine given flickers shouldn't be counted as "in"
            self.check_noise_off()
        

buzzer = Buzzer()
buzzer.noise_loop()