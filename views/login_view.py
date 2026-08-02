import customtkinter as ctk
from tkinter import messagebox
from models.auth_model import AuthModel

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class LoginWindow(ctk.CTk):
    def __init__(self, on_success_callback):
        super().__init__()
        self.on_success_callback = on_success_callback
        self.title("Enterprise ERP v1.0 - Authorization Secure Gateway")
        self.geometry("450x550")
        self.resizable(False, False)
        self.build_ui_nodes()

    def build_ui_nodes(self):
        self.frame = ctk.CTkFrame(master=self, corner_radius=15)
        self.frame.pack(pady=40, padx=40, fill="both", expand=True)

        self.label = ctk.CTkLabel(master=self.frame, text="SECURE CONSOLE", font=("Helvetica", 24, "bold"))
        self.label.pack(pady=30, padx=10)

        self.username_input = ctk.CTkEntry(master=self.frame, width=280, placeholder_text="Username")
        self.username_input.pack(pady=15, padx=10)
        self.username_input.insert(0, "admin")

        self.password_input = ctk.CTkEntry(master=self.frame, width=280, placeholder_text="Password", show="*")
        self.password_input.pack(pady=15, padx=10)
        self.password_input.insert(0, "admin123")

        self.login_btn = ctk.CTkButton(master=self.frame, width=220, text="Authenticate", corner_radius=8, font=("Helvetica", 14, "bold"), command=self.attempt_login)
        self.login_btn.pack(pady=30, padx=10)
        
        # Enable pressing enter to execute login operations immediately
        self.bind('<Return>', lambda event: self.attempt_login())

        # Automatically trigger login after UI renders
        self.after(200, self.attempt_login)

    def attempt_login(self):
        user = self.username_input.get().strip()
        pwd = self.password_input.get()
        
        session = AuthModel.authenticate_user(user, pwd)
        if session:
            self.destroy()
            self.on_success_callback(session)
        else:
            messagebox.showerror("Access Denied", "Invalid Cryptographic Handshake / Authentication Failure.")