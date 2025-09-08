import tkinter as tk
from tkinter import messagebox, ttk
import requests
from datetime import datetime, timedelta

SERVER_URL = "http://127.0.0.1:5000"

def create_license():
    user = user_entry.get().strip()
    duration_value = duration_entry.get().strip()
    duration_unit = duration_unit_var.get()

    if not user or not duration_value.isdigit():
        messagebox.showerror("Error", "Please enter a valid user and duration.")
        return

    duration_value = int(duration_value)
    response = requests.post(f"{SERVER_URL}/create_license", json={"user": user, "duration": duration_value, "unit": duration_unit.lower()})
    if response.status_code == 200:
        update_license_list()
        messagebox.showinfo("Success", "License created successfully!")
    else:
        messagebox.showerror("Error", "Failed to create license.")

def add_time():
    user = user_entry.get().strip()
    duration_value = duration_entry.get().strip()
    duration_unit = duration_unit_var.get()

    if not user or not duration_value.isdigit():
        messagebox.showerror("Error", "Please enter a valid user and duration.")
        return

    duration_value = int(duration_value)
    response = requests.post(f"{SERVER_URL}/extend_license", json={"user": user, "duration": duration_value, "unit": duration_unit.lower()})
    if response.status_code == 200:
        update_license_list()
        messagebox.showinfo("Success", "Time added successfully!")
    else:
        messagebox.showerror("Error", "Failed to add time.")

def suspend_user():
    user = user_entry.get().strip()
    if not user:
        messagebox.showerror("Error", "Please enter a valid user.")
        return

    response = requests.post(f"{SERVER_URL}/suspend_user", json={"user": user})
    if response.status_code == 200:
        update_license_list()
        messagebox.showinfo("Success", "User suspended successfully!")
    else:
        messagebox.showerror("Error", "Failed to suspend user.")

def update_license_list():
    response = requests.get(f"{SERVER_URL}/licenses")
    if response.status_code == 200:
        licenses = response.json()
        license_listbox.delete(0, tk.END)
        for user, details in licenses.items():
            expiry_time = datetime.fromisoformat(details["expiry"])
            remaining_time = expiry_time - datetime.now()
            status = details.get("status", "active")
            license_listbox.insert(tk.END, f"User: {user} - Key: {details['key']} - Expires in: {format_remaining_time(remaining_time)} - Status: {status}")
    else:
        messagebox.showerror("Error", "Failed to load licenses.")

def format_remaining_time(remaining_time):
    days, seconds = divmod(remaining_time.total_seconds(), 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{int(days)}d {int(hours)}h {int(minutes)}m"

admin_root = tk.Tk()
admin_root.title("Admin Panel")

tk.Label(admin_root, text="User:").grid(row=0, column=0, padx=5, pady=5)
user_entry = tk.Entry(admin_root)
user_entry.grid(row=0, column=1, padx=5, pady=5)

tk.Label(admin_root, text="Duration:").grid(row=1, column=0, padx=5, pady=5)
duration_entry = tk.Entry(admin_root)
duration_entry.grid(row=1, column=1, padx=5, pady=5)

duration_unit_var = tk.StringVar(value="Minutes")
duration_unit_menu = ttk.Combobox(admin_root, textvariable=duration_unit_var, values=["Minutes", "Hours", "Days"])
duration_unit_menu.grid(row=1, column=2, padx=5, pady=5)

tk.Button(admin_root, text="Create License", command=create_license).grid(row=2, column=0, padx=5, pady=10)
tk.Button(admin_root, text="Add Time", command=add_time).grid(row=2, column=1, padx=5, pady=10)
tk.Button(admin_root, text="Suspend User", command=suspend_user).grid(row=2, column=2, padx=5, pady=10)

tk.Label(admin_root, text="Licenses:").grid(row=3, column=0, columnspan=3, padx=5, pady=5)
license_listbox = tk.Listbox(admin_root, height=10, width=80)
license_listbox.grid(row=4, column=0, columnspan=3, padx=5, pady=5)

update_license_list()
admin_root.mainloop()
