'''
Last updated: 2024-08-19
WIP in an attempt to unify all stages of training into one set of codes.

Tentative training plan:
    00  Light cue indicates water availability at random times
    01  Noise on → entry into Center → noise off → LED on, left/right indicates corresponding water availability
    02  Noise on → entry into Center → noise off → [RANDOM DELAY] LED on, up to 1/2 of max delay? (randomly draws a time between that and 90% of that)
    10  Progressively lengthens the delay between entry to LED on for the Wait port, while reducing the occurrence of Offer port availability to ensure exposure to the wait
        **Allows animals to proceed through a trial even when they enter the wrong port
    20  Full task structure; initial Offer times are randomized and increment up/down given animal's choice; introduced block design by varying Wait reward magnitude
        **Potentially including a Forgo topology (when Offer becomes available upon Center entry)
'''


import os
import tkinter as tk
from tkinter import ttk
from infrastructure.classes import *


def main():

    current_animals = ['039', '040', '041', '042', '043', '044']
    current_cohort = 'SEP2024'
    rig = os.getlogin()
    path_save_file = str('/home/' + rig + '/Desktop/data')

    mouse_name = mouse_name_entry.get()
    animal_weight = weight_entry.get()
    wait_delay = delay_entry.get()
    session_duration = session_duration_entry.get()
    session_type = session_type_entry.get()
    print(f'Mouse: JC{mouse_name} \n Weight: {animal_weight} (g) \n Delay: {wait_delay} (s) \n Session Length: {session_duration} (min) \n Session Type: {session_type}')

    if mouse_name in current_animals:
        cohort = current_cohort
    elif mouse_name == 'test':
        cohort = 'TEST'
    
    # Session + Port Information
    ''' as of now, 'delay_mode' is not in use, only for informative purpose
        trial logic is hardcoded under Session -> set_next_trial() '''
    if session_type == 'Stage 00 - Visual':
        specSession = {
            'stage': '00',
            'block': False,
            'offer_wait_frequency': [0.5, 0.5],  # not flexible in classes.py
            'delay_max': 0,
            'audio': False,
            'visual': True,
            'allow_false_entry': True
        }
        specCenter = {
            'type': 'Center',
            'availability': True,
            'delay_mode': None,
            'flicker_tolerance': 0.15,
            'volume': None,
        }
        specOffer = {
            'type': 'Offer',
            'availability': False,
            'delay_mode': None,
            'flicker_tolerance': 0.15,
            'volume': 1.5
        }
        specWait = {
            'type': 'Wait',
            'availability': False,
            'delay_mode': None,
            'flicker_tolerance': 0.15,
            'volume': 1.5
        }
    elif session_type == 'Stage 01 - Audiovisual':
        specSession = {
            'stage': '01',
            'block': False,
            'offer_wait_frequency': [0.5, 0.5],  # not flexible in classes.py
            'delay_max': 0,
            'audio': True,
            'visual': True,
            'allow_false_entry': True
        }
        specCenter = {
            'type': 'Center',
            'availability': True,
            'delay_mode': None,
            'flicker_tolerance': 0.15,
            'volume': None,
        }
        specOffer = {
            'type': 'Offer',
            'availability': False,
            'delay_mode': None,
            'flicker_tolerance': 0.15,
            'volume': 1.5
        }
        specWait = {
            'type': 'Wait',
            'availability': False,
            'delay_mode': None,
            'flicker_tolerance': 0.15,
            'volume': 1.5
        }
    elif session_type == 'Stage 05 - Delay':
        specSession = {
            'stage': '05',
            'block': False,
            'offer_wait_frequency': [0.5, 0.5],  # not flexible in classes.py
            'delay_max': None,  # set by user, 0->5?
            'audio': True,
            'visual': True,
            'allow_false_entry': True
        }
        specCenter = {
            'type': 'Center',
            'availability': True,
            'delay_mode': None,
            'flicker_tolerance': 0.15,
            'volume': None,
        }
        specOffer = {
            'type': 'Offer',
            'availability': False,
            'delay_mode': 'random',  # meaning randomized, < max delay
            'flicker_tolerance': 0.15,
            'volume': 1.5
        }
        specWait = {
            'type': 'Wait',
            'availability': False,
            'delay_mode': 'random',  # meaning randomized, < max delay
            'flicker_tolerance': 0.15,
            'volume': 2
        }
    elif session_type == 'Stage 10 - Wait':
        specSession = {
            'stage': '10',
            'block': False,
            'offer_wait_frequency': [0.25, 1],  # 75% forced Wait trials
            'delay_max': None,  # progressively lengthens across sessions, 5->10?
            'audio': True,
            'visual': True,
            'allow_false_entry': False
        }
        specCenter = {
            'type': 'Center',
            'availability': True,
            'delay_mode': None,
            'flicker_tolerance': 0.15,
            'volume': None,
        }
        specOffer = {
            'type': 'Offer',
            'availability': False,
            'delay_mode': 'random',  # meaning randomized, < max delay
            'flicker_tolerance': 0.15,
            'volume': 1.5
        }
        specWait = {
            'type': 'Wait',
            'availability': False,
            'delay_mode': 'fixed_max',  # meaning always max delay (set by user)
            'flicker_tolerance': 0.15,
            'volume': 3
        }
    elif session_type == 'Stage 11 - Offer':
        specSession = {
            'stage': '11',
            'block': True,
            'offer_wait_frequency': [0.9, 1],  # 10% forced Wait trials
            'delay_max': 10,
            'increment_range': [0.25, 1],  # for offer_time, randomly drawn
            'audio': True,
            'visual': True,
            'allow_false_entry': False
        }
        specCenter = {
            'type': 'Center',
            'availability': True,
            'delay_mode': None,
            'flicker_tolerance': 0.15,
            'volume': None,
        }
        specOffer = {
            'type': 'Offer',
            'availability': False,
            'delay_mode': 'incremental',  # meaning random initial delay, then up/down given animal's choice
            'flicker_tolerance': 0.15,
            'volume': 1.5
        }
        specWait = {
            'type': 'Wait',
            'availability': False,
            'delay_mode': 'fixed_max',  # meaning always max delay
            'flicker_tolerance': 0.15,
            'volume': [2, 3, 4]
        }

    session = Session(mouse_name, animal_weight, cohort, rig, path_save_file, specSession, [specCenter, specOffer, specWait], total_time=int(session_duration))
    session.run_session()


def update_defaults(*arg):
    ''' a method for specifying certain task parameters based on the training stage '''
    session_type = session_type_entry.get()
    
    if session_type == 'Stage 00 - Visual':
        delay_entry.set(0)
        # session_duration_entry is user-specified
    elif session_type == 'Stage 01 - Audiovisual':
        delay_entry.set(0)
        # session_duration_entry is user-specified
    elif session_type == 'Stage 05 - Delay':
        # delay_entry is user-specified (randomized)
        session_duration_entry.set(45)
    elif session_type == 'Stage 10 - Wait':
        # delay_entry is user-specified
        session_duration_entry.set(45)
    elif session_type == 'Stage 11 - Offer':
        delay_entry.set(10)
        session_duration_entry.set(45)


# Main Window
root = tk.Tk()
root.title("Start Training!")

# Mouse Information
mouse_name_label = tk.Label(root, text="Mouse Name:")
mouse_name_label.grid(row=0, column=0, padx=10, pady=10)
mouse_name_entry = tk.Entry(root)
mouse_name_entry.grid(row=0, column=1, padx=10, pady=10)
weight_label = tk.Label(root, text="Weight:")
weight_label.grid(row=1, column=0, padx=10, pady=10)
weight_entry = tk.Entry(root)
weight_entry.grid(row=1, column=1, padx=10, pady=10)

# Session Specs (Dropdown Menu)
session_type_entry = tk.StringVar()
session_type_entry.set("")  # Default: Empty
session_type_label = tk.Label(root, text="Session Type:")
session_type_label.grid(row=2, column=0, padx=10, pady=10)
session_type_menu = ttk.Combobox(root, textvariable=session_type_entry)
session_type_menu['values'] = ("Stage 00 - Visual",
                       "Stage 01 - Audiovisual",
                       "Stage 05 - Delay",
                       "Stage 10 - Wait",
                       "Stage 11 - Offer")
session_type_menu.grid(row=2, column=1, padx=10, pady=10)
session_type_entry.trace_add('write', update_defaults)  # Bind the update_defaults function to the dropdown menu selection

# Session Type-Specific Fields Set-up
delay_label = tk.Label(root, text="Wait Time:")
delay_label.grid(row=3, column=0, padx=10, pady=10)
delay_entry = tk.DoubleVar()
delay_entry = tk.Entry(root, textvariable=delay_entry)
delay_entry.grid(row=3, column=1, padx=10, pady=10)
session_duration_label = tk.Label(root, text="Session Duration:")
session_duration_label.grid(row=4, column=0, padx=10, pady=10)
session_duration_entry = tk.DoubleVar()
session_duration_entry = tk.Entry(root, textvariable=session_duration_entry)
session_duration_entry.grid(row=4, column=1, padx=10, pady=10)

# Start Button
start_button = tk.Button(root, text="Start", command=main)
start_button.grid(row=5, column=0, columnspan=2, padx=10, pady=10)

root.mainloop()
