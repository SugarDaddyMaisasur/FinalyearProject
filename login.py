import tkinter as tk
from tkinter import messagebox, simpledialog
from tkinter import ttk
import mysql.connector
import subprocess
import requests
import random
import sys
from dotenv import load_dotenv
import os

# ---------------- CONFIG ---------------- #
load_dotenv()
BOT_TOKEN = os.getenv("API_KEY")
# CHAT_ID = "-4911405168"

# MySQL connection
conn = mysql.connector.connect(
    host=os.getenv("host"),
    user=os.getenv("user"),
    password=os.getenv("password"),
    database="Login"
)
cursor = conn.cursor()

# ---------------- UTILS ---------------- #
def send_otp_via_telegram(otp,chat_id):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": f"Your OTP is: {otp}"}
    requests.post(url, data=payload)
    print(chat_id)

def verify_otp(expected_otp, entered_otp):
    return str(expected_otp) == str(entered_otp)

# ---------------- GUI ---------------- #
class LoginApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Secure Login System")
        self.root.geometry("400x550")
        self.root.resizable(False, False)
        self.root.configure(bg="#f0f2f5")
        
        self.mode = "login"  # "login" or "signup"
        
        self.frame = tk.Frame(self.root, bg="#ffffff", bd=0, relief="ridge")
        self.frame.place(relx=0.5, rely=0.5, anchor="center", width=350, height=450)
        
        # Title
        self.title_label = tk.Label(self.frame, text="Login", font=("Arial", 24, "bold"), bg="#ffffff")
        self.title_label.pack(pady=20)
        
        # Username
        tk.Label(self.frame, text="Username", bg="#ffffff", anchor="w").pack(fill="x", padx=20)
        self.username_entry = ttk.Entry(self.frame)
        self.username_entry.pack(fill="x", padx=20, pady=5)
        
        # Password
        tk.Label(self.frame, text="Password", bg="#ffffff", anchor="w").pack(fill="x", padx=20)
        self.password_entry = ttk.Entry(self.frame, show="*")
        self.password_entry.pack(fill="x", padx=20, pady=5)
        
        # Signup-only fields (hidden initially)
        self.retype_label = tk.Label(self.frame, text="Retype Password", bg="#ffffff", anchor="w")
        self.retype_entry = ttk.Entry(self.frame, show="*")
        
        self.chat_id_label = tk.Label(self.frame, text="Telegram Chat ID for OTP", bg="#ffffff", anchor="w")
        self.chat_id_entry = ttk.Entry(self.frame)
        
        # Buttons frame at bottom
        self.button_frame = tk.Frame(self.frame, bg="#ffffff")
        self.button_frame.pack(side="bottom", fill="x", pady=20)
        
        self.submit_btn = tk.Button(self.button_frame, text="Login", bg="#4CAF50", fg="white",
                                    font=("Arial", 14), command=self.submit)
        self.submit_btn.pack(fill="x", padx=20, pady=(0,5))
        
        self.toggle_btn = tk.Button(self.button_frame, text="Switch to Signup", bg="#ffffff",
                                    fg="#007BFF", bd=0, command=self.toggle_mode)
        self.toggle_btn.pack(fill="x", padx=20)
    
    def toggle_mode(self):
        if self.mode == "login":
            self.mode = "signup"
            self.title_label.config(text="Signup")
            self.submit_btn.config(text="Signup")
            self.toggle_btn.config(text="Switch to Login")
            
            # Pack signup fields above buttons
            self.retype_label.pack(fill="x", padx=20, pady=(10,0))
            self.retype_entry.pack(fill="x", padx=20, pady=(0,5))
            self.chat_id_label.pack(fill="x", padx=20, pady=(10,0))
            self.chat_id_entry.pack(fill="x", padx=20, pady=(0,5))
        else:
            self.mode = "login"
            self.title_label.config(text="Login")
            self.submit_btn.config(text="Login")
            self.toggle_btn.config(text="Switch to Signup")
            
            # Hide signup fields
            self.retype_label.pack_forget()
            self.retype_entry.pack_forget()
            self.chat_id_label.pack_forget()
            self.chat_id_entry.pack_forget()
    
    def submit(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        telegram_chat_id=self.chat_id_entry.get().strip()
        
        if not username or not password:
            messagebox.showerror("Error", "Username and Password are required")
            return
        
        if self.mode == "signup":
            re_password = self.retype_entry.get().strip()
            if password != re_password:
                messagebox.showerror("Error", "Passwords do not match")
                return
            
            # Check if username exists
            cursor.execute("SELECT * FROM Users WHERE username=%s AND Telegram_BotID=%s", (username,telegram_chat_id))
            if cursor.fetchone():
                messagebox.showerror("Error", "Username already exists or you have entered wrong chat id")
                return
            
            # Insert new user
            cursor.execute("INSERT INTO Users (username, password,Telegram_BotID) VALUES (%s, %s,%s)", (username, password,telegram_chat_id))
            conn.commit()
            messagebox.showinfo("Success", "Signup successful! Please login.")
            self.toggle_mode()
        
        else:  # login
            cursor.execute("SELECT * FROM Users WHERE username=%s AND password=%s", (username, password))
            if cursor.fetchone():
                otp = random.randint(100000, 999999)
                cursor.execute("SELECT Telegram_BotID FROM Users WHERE username=%s AND password=%s", (username,password))
                telegram_chat_id = cursor.fetchone()
                send_otp_via_telegram(otp,telegram_chat_id)
                
                entered_otp = simpledialog.askstring(f"OTP Verification", "Enter OTP sent to telegram-bot:")
                if verify_otp(otp, entered_otp):
                    messagebox.showinfo("Success", "Login successful!")
                    subprocess.Popen([sys.executable, "main.py"])
                    self.root.destroy()
                else:
                    messagebox.showerror("Error", "Invalid OTP")
            else:
                messagebox.showerror("Error", "Invalid username or password")

# ---------------- RUN APP ---------------- #
if __name__ == "__main__":
    root = tk.Tk()
    app = LoginApp(root)
    root.mainloop()
