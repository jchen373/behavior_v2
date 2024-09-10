import os
from datetime import datetime
from picamera2 import Picamera2
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QSize, QPoint

class Camera:

    def __init__(self, picture_folder, mouse_name):
        self.picam2 = Picamera2()

        # Logging the configuration process
        print("Creating preview configuration")
        preview_config = self.picam2.create_preview_configuration(main={"size": (720, 720)})
        self.picam2.configure(preview_config)

        session_time = datetime.now()
        session_datetime = session_time.strftime("%Y%m%d%H%M%S")
        self.path_save_picture = os.path.join(picture_folder, mouse_name, session_datetime)

        if not os.path.exists(self.path_save_picture):
            os.makedirs(self.path_save_picture)
            print(f"Created path: {self.path_save_picture}")

        # Initialize QApplication and log it
        print("Initializing QApplication")
        self.app = QApplication([])

    def on(self):
        try:
            print("Starting camera preview with QtPreview=True...")
            self.picam2.start_preview(QtPreview=True)
            print("Preview window should be visible")

            self.picam2.start()
            print("Camera started successfully")
        except Exception as e:
            print(f"Error during preview: {e}")
        
        # Start the Qt event loop
        try:
            print("Starting the Qt event loop...")
            self.app.exec()
            print("Qt event loop running")
        except Exception as e:
            print(f"Error in Qt event loop: {e}")

        self.camera_on = True

   # Main execution starts here
if __name__ == "__main__":
    picture_folder = "pictures"
    mouse_name = "mouse1"
    
    print("Initializing camera")
    camera = Camera(picture_folder, mouse_name)
    
    print("Turning camera on")
    camera.on()
