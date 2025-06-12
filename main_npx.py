'''
Last updated: 2025-05-05
Description:
    Finalized version for npx recording sessions. Should be the same old + sync streams & basler cam triggers.
    Also, finally fixed the occupancy conflict when retrieving reward at side ports.
'''


import os
import tkinter as tk
from tkinter import ttk
import tkinter.font as tkFont
from infrastructure.classes_npx import *


def main():

    current_animals = ['039', '040', '041', '042', '043', '044']
    current_cohort = 'SEP2024_NPX'
    rig = os.getlogin()
    path_save_file = str('/home/' + rig + '/Desktop/data')

    mouse_name = mouse_name_entry.get()
    animal_weight = weight_entry.get()
    min_wait = min_wait_entry.get()
    max_wait = max_wait_entry.get()
    step_criterion = step_criterion_entry.get()
    target_criterion = target_criterion_entry.get()
    print(f'\n********Session Information********')
    print(f'Mouse: JC{mouse_name} \nWeight: {animal_weight} (g) \nSession Type: Recording \nStart Delay: {min_wait} (s) \nTarget Delay: {max_wait} (s) \n')

    if mouse_name in current_animals:
        cohort = current_cohort
    elif mouse_name == 'test':
        cohort = 'TEST'
    
    # Session + Port Information
    specSession = {
        'stage': '99',
        'block': False,
        'offer_wait_frequency': [0.50, 1],
        'delay_min': float(min_wait),
        'delay_max': float(max_wait),
        'step_criterion': int(step_criterion),
        'target_criterion': int(target_criterion),
        'audio': False,
        'visual': True,
        'allow_false_entry': False
    }
    specCenter = {
        'type': 'Center',
        'availability': True,
        'delay_mode': None,
        'flicker_tolerance': 0.25,
        'volume': None,
    }
    specOffer = {
        'type': 'Offer',
        'availability': False,
        'delay_mode': 'random',
        'flicker_tolerance': 0.1,  # not effective
        'volume': 2.5
    }
    specWait = {
        'type': 'Wait',
        'availability': False,
        'delay_mode': 'fixed_max',  # meaning always max delay (set by user)
        'flicker_tolerance': 0.1,  # not effective
        'volume': 5
    }

    session = Session(mouse_name, animal_weight, cohort, rig, path_save_file, specSession, [specCenter, specOffer, specWait], view=False)
    session.run_session()
    

# Main Window
root = tk.Tk()
root.title("Start Training!")

# Mouse Information
mouse_name_label = tk.Label(root, text="Mouse Name:")
mouse_name_label.grid(row=0, column=0, padx=10, pady=10, sticky='e')
mouse_name_entry = tk.Entry(root)
mouse_name_entry.grid(row=0, column=1, padx=10, pady=10)
weight_label = tk.Label(root, text="Weight:")
weight_label.grid(row=1, column=0, padx=10, pady=10, sticky='e')
weight_entry = tk.Entry(root)
weight_entry.grid(row=1, column=1, padx=10, pady=10)

# Session Specs (Label Only)
session_type_label1 = tk.Label(root, text="Session Type:")
session_type_label1.grid(row=2, column=0, padx=10, pady=10, sticky='e')
session_type_label2 = tk.Label(root, text="Recording")
session_type_label2.grid(row=2, column=1, padx=10, pady=10, sticky='w')

# Session Type-Specific Fields Set-up
min_wait_var = tk.DoubleVar(value="10")
max_wait_var = tk.DoubleVar(value="10")
step_criterion_var = tk.DoubleVar(value="0")
target_criterion_var = tk.DoubleVar(value="250")

min_wait_label = tk.Label(root, text="Start Wait Time:")
min_wait_label.grid(row=3, column=0, padx=10, pady=10, sticky='e')
min_wait_entry = tk.Entry(root, textvariable=min_wait_var)
min_wait_entry.grid(row=3, column=1, padx=10, pady=10)

max_wait_label = tk.Label(root, text="Target Wait Time:")
max_wait_label.grid(row=4, column=0, padx=10, pady=10, sticky='e')
max_wait_entry = tk.Entry(root, textvariable=max_wait_var)
max_wait_entry.grid(row=4, column=1, padx=10, pady=10)

step_criterion_label = tk.Label(root, text="Step Criterion:")
step_criterion_label.grid(row=5, column=0, padx=10, pady=10, sticky='e')
step_criterion_entry = tk.Entry(root, textvariable=step_criterion_var)
step_criterion_entry.grid(row=5, column=1, padx=10, pady=10)

target_criterion_label = tk.Label(root, text="Target Criterion:")
target_criterion_label.grid(row=6, column=0, padx=10, pady=10, sticky='e')
target_criterion_entry = tk.Entry(root, textvariable=target_criterion_var)
target_criterion_entry.grid(row=6, column=1, padx=10, pady=10)

# Start Button
start_button = tk.Button(root, text="Start", command=main)
start_button.grid(row=7, column=0, columnspan=2, padx=10, pady=10)

root.mainloop()
