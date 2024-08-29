import tkinter as tk
import random
import json
from datetime import datetime
import os

# Function to shuffle the list and display in a new window
def shuffle_list():
    try:
        input_list = entry_list.get().split(',')
        original_indices = list(range(1, len(input_list) + 1))  # Create a list of original indices
        
        shuffled_list = list(zip(input_list, original_indices))
        random.shuffle(shuffled_list)
        
        shuffled_names, shuffled_original_indices = zip(*shuffled_list)
        
        # Create the shuffled order based on the new indices
        shuffled_order = [shuffled_original_indices.index(i) + 1 for i in original_indices]
        
        # Create a new window for the results
        result_window = tk.Toplevel(root)
        result_window.title("Shuffled Order")
        
        for i, item in enumerate(shuffled_names):
            tk.Label(result_window, text=item, font=("Helvetica", 16)).grid(row=i, column=0, padx=10, pady=5)
        
        # Get current date and time
        now = datetime.now()
        current_date = now.strftime("%Y-%m-%d")
        current_time = now.strftime("%H:%M:%S")
        
        # Create the dictionary for JSON
        result_dict = {
            'date': current_date,
            'time': current_time,
            'mouse order': list(shuffled_names),
            'order': shuffled_order
        }
        
        # Generate the custom filename
        file_date = now.strftime("%Y%m%d")
        filename = f"mouse_order_{file_date}.json"
        
        # Designate the save location
        rig = os.getlogin()
        path_save_file = os.path.join('/home', rig, 'Desktop', 'meta')
        
        # Create the directory if it doesn't exist
        if not os.path.exists(path_save_file):
            os.makedirs(path_save_file)
        
        # Save to a JSON file
        full_path = os.path.join(path_save_file, filename)
        with open(full_path, 'w') as json_file:
            json.dump(result_dict, json_file, indent=4)
        
        result_label.config(text=f"File saved to: {full_path}")
        
    except Exception as e:
        result_label.config(text=f"Error: {str(e)}")

# Create the main window
root = tk.Tk()
root.title("Mouse Shuffler")

# Create and place the widgets
label_list = tk.Label(root, text="Enter mouse names:")
label_list.grid(row=0, column=0, padx=5, pady=5)

entry_list = tk.Entry(root, width=50)
entry_list.grid(row=1, column=0, padx=5, pady=5)

# Set a default value for the entry field
current_cohort = "039,040,041,042,043,044" # "030,031,032,033,034,035,036,037,038"
entry_list.insert(0, current_cohort)

shuffle_button = tk.Button(root, text="Reorder!", command=shuffle_list)
shuffle_button.grid(row=2, column=0, pady=10)

# Placeholder label for potential error messages and file path
result_label = tk.Label(root, text="", font=("Helvetica", 16))
result_label.grid(row=3, column=0, columnspan=2, pady=10)

# Run the application
root.mainloop()
