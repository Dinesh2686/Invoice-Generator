import sys
from config.db_config import DatabaseConnection
from views.login_view import LoginWindow
from views.dashboard_view import MainDashboard
import tkinter as tk
from tkinter import messagebox

def initialization_bootstrap_sequence():
    """Validates structural operational paths before initializing UI loops."""
    try: 
        DatabaseConnection.initialize_pool()
    except Exception as e:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Critical Boot Failure", 
            f"Failed to connect to the central MySQL instance database cluster.\nDetails: {e}\n\nPlease check your db_config.py configurations."
        )
        sys.exit(1)

def launch_application():
    initialization_bootstrap_sequence()

    def load_dashboard_session(validated_user_token):
        app_workspace = MainDashboard(user_session=validated_user_token)
        app_workspace.mainloop()

    # Bypass Secure Access Login Portal and launch dashboard directly
    bypass_session = {"id": 1, "role": "Admin", "name": "System Admin"}
    load_dashboard_session(bypass_session)

if __name__ == "__main__":
    launch_application()