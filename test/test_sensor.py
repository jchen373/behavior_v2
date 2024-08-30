import RPi.GPIO as GPIO
import time

class Test:

    def __init__(self):
        # Assume head_pin and lick_pin are assigned to appropriate GPIO pins
        self.head_pin = 12
        self.lick_pin = 16
        self.head_status = 0
        self.lick_status = 0
        self.head_status_change = 0
        self.lick_status_change = 0
        self.session = "SessionExample"  # Example session identifier

        # GPIO setup
        self.setup_gpio()

    def setup_gpio(self):
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        GPIO.setup(self.head_pin, GPIO.IN)
        GPIO.setup(self.lick_pin, GPIO.IN)

    def head_status_update(self):
        self.head_status_change = GPIO.input(self.head_pin) - self.head_status
        self.head_status += self.head_status_change
        if self.head_status > 1 or self.head_status < 0:
            raise Exception(f'Current head status is registered as {self.head_status}')
        if self.head_status_change == 1:
            self.last_entry_time = time.time()
            self.log(5, 1)
        elif self.head_status_change == -1:
            self.last_exit_time = time.time()
            self.log(5, -1)

    def lick_status_update(self):
        self.lick_status_change = GPIO.input(self.lick_pin) - self.lick_status
        self.lick_status += self.lick_status_change
        if self.lick_status > 1 or self.lick_status < 0:
            raise Exception(f'Current lick status is registered as {self.lick_status}')
        if self.lick_status_change == 1:
            self.log(6, 1, p=False)
        elif self.lick_status_change == -1:
            self.log(6, -1, p=False)

    def log(self, event_code, status, p=True):
        """Logs the event (simplified for this example)."""
        print(f"Logging event {event_code} with status {status}")

    def monitor(self):
        """Continuously monitors the head and lick status."""
        print("Monitoring head and lick status. Press Ctrl+C to stop.")
        try:
            while True:
                self.head_status_update()
                self.lick_status_update()
                time.sleep(0.01)  # Polling interval (adjust as necessary)
        except KeyboardInterrupt:
            print("Stopping monitoring...")
        finally:
            GPIO.cleanup()

if __name__ == "__main__":
    test = Test()
    test.monitor()
