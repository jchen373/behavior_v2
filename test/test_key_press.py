import tkinter as tk

def key_pressed(event):
    print(f"Key pressed: {event.char}")

root = tk.Tk()
root.title("Key Binding Test")

# Focus-related settings
root.lift()
root.attributes('-topmost', True)
root.focus_force()

root.bind('<Key>', key_pressed)

root.mainloop()
