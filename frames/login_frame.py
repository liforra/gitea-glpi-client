"""
This file defines the login page UI of the application.
https://docs.python.org/3/library/tkinter.html
"""

import tkinter as tk
from tkinter import ttk
from api.glpi_api import GLPIClient
from utils.logger_setup import logger

class LoginFrame:
    """
    A class representing the login page of the application.
    """
    
    def __init__(self, parent, app):
        """
        Initialize the login frame.
        
        Args:
            parent: The parent widget (notebook tab)
            app: The main application instance
        """
        # Store reference to the main app to access shared data and methods
        self.app = app
        
        # Create the frame that will contain all the login UI elements
        self.frame = ttk.Frame(parent, padding=5)
        
        # Create the login UI elements
        self._build_ui()
        
        # Create API client for login operations
        self.api_client = GLPIClient()
    
    def _build_ui(self):
        """
        Build and layout all UI elements for the login page.
        
        This method is prefixed with an underscore (_) which is a Python convention
        to indicate it's an "internal" method, not meant to be called from outside the class.
        https://peps.python.org/pep-0008/#method-names-and-instance-variables
        """
        # Main container with padding
        content = ttk.Frame(self.frame, padding=15)
        content.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Header section
        header = ttk.Frame(content)
        header.pack(fill="x", pady=(0, 20))
        
        title_label = ttk.Label(header, text="GLPI Client", style='Header.TLabel')
        title_label.pack(pady=5)
        
        subtitle = ttk.Label(header, text="Connect to GLPI API", style='Subheader.TLabel')
        subtitle.pack()
        
        # Form container
        form = ttk.Frame(content, padding=10)
        form.pack(fill="both", expand=True)
        
        # Username field
        username_frame = ttk.Frame(form)
        username_frame.pack(fill="x", pady=(0, 15))
        
        username_label = ttk.Label(username_frame, text="Username")
        username_label.pack(anchor="w", pady=(0, 5))
        
        self.username_var = tk.StringVar()
        username_entry = ttk.Entry(username_frame, textvariable=self.username_var, width=40)
        username_entry.pack(fill="x", ipady=2)
        
        # Password field
        password_frame = ttk.Frame(form)
        password_frame.pack(fill="x", pady=(0, 15))
        
        password_label = ttk.Label(password_frame, text="Password")
        password_label.pack(anchor="w", pady=(0, 5))
        
        self.password_var = tk.StringVar()
        password_entry = ttk.Entry(password_frame, textvariable=self.password_var, show="•", width=40)
        password_entry.pack(fill="x", ipady=2)
        
        # Options
        options_frame = ttk.Frame(form)
        options_frame.pack(fill="x", pady=(0, 20))
        
        # Remember me checkbox
        self.remember_var = tk.BooleanVar(value=False)
        remember_check = ttk.Checkbutton(options_frame, text="Remember me", variable=self.remember_var)
        remember_check.pack(side="left", padx=(0, 20))
        
        # Verify SSL checkbox
        self.verify_ssl_var = tk.BooleanVar(value=self.app.verify_ssl)
        ssl_check = ttk.Checkbutton(options_frame, text="Verify SSL", variable=self.verify_ssl_var)
        ssl_check.pack(side="left")
        
        # Buttons
        buttons_frame = ttk.Frame(form)
        buttons_frame.pack(fill="x", pady=(0, 20))
        
        # Login button
        self.login_button = ttk.Button(
            buttons_frame, 
            text="Login", 
            command=self.login,
            style="Accent.TButton" if hasattr(self.app.theme_manager, 'theme_type') and 
                                    self.app.theme_manager.theme_type == "sv_ttk" else "TButton",
            cursor="hand2"  # Change cursor to hand when hovering over button
        )
        self.login_button.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Logout button
        self.logout_button = ttk.Button(
            buttons_frame, 
            text="Logout", 
            command=self.logout, 
            state="disabled",  # Initially disabled until logged in
            cursor="hand2"
        )
        self.logout_button.pack(side="left", fill="x", expand=True)
        
        # Session information section
        status_frame = ttk.LabelFrame(form, text="Session Information", padding=10)
        status_frame.pack(fill="x", pady=(0, 10))
        
        # Token display
        token_frame = ttk.Frame(status_frame)
        token_frame.pack(fill="x", pady=5)
        
        token_label = ttk.Label(token_frame, text="Token:")
        token_label.pack(side="left", anchor="w")
        
        self.token_var = tk.StringVar()
        token_entry = ttk.Entry(token_frame, textvariable=self.token_var, state="readonly")
        token_entry.pack(side="left", fill="x", expand=True, padx=(10, 0))
        
        # Status message
        self.status_var = tk.StringVar()
        self.status_label = ttk.Label(status_frame, textvariable=self.status_var)
        self.status_label.pack(anchor="w", pady=(10, 0))
        
        # Set initial focus to username field
        username_entry.focus()
    
    def login(self):
        """
        Handle the login process when the login button is clicked.
        """
        username = self.username_var.get()
        password = self.password_var.get()
        verify_ssl = self.verify_ssl_var.get()
        remember_me = self.remember_var.get()
        
        # Clear status and token display
        self.status_var.set("")
        self.token_var.set("")
        
        # Update button state to show login in progress
        self.login_button.configure(text="Logging in...", state="disabled")
        self.app.root.update_idletasks()  # Force UI to update
        
        # Try to login using the API client
        success, result = self.api_client.init_session(username, password, verify_ssl)
        
        if success:
            # Login successful
            session_token = result
            
            # Store session token in app for use in other parts of the application
            self.app.session_token = session_token
            
            # Save credentials if remember me is checked
            if remember_me:
                self.app.saved_username = username
                self.app.config_manager.save_config(username, session_token, verify_ssl)
            else:
                self.app.config_manager.clear_saved_credentials()
                # Still save the SSL setting even if not remembering credentials
                self.app.config_manager.save_config(None, None, verify_ssl)
            
            # Update UI to reflect logged in state
            self.token_var.set(session_token)
            self.status_var.set("Login successful!")
            self.status_label.configure(foreground=self.app.theme_manager.colors["success"])
            
            self.logout_button.configure(state="normal")
            
            # Enable search tab and switch to it
            self.app.notebook.tab(1, state="normal")
            self.app.notebook.select(1)
        else:
            # Login failed, display error message
            error_msg = result
            self.status_var.set(error_msg)
            self.status_label.configure(foreground=self.app.theme_manager.colors["error"])
            self.logout_button.configure(state="disabled")
        
        # Reset button state
        self.login_button.configure(text="Login", state="normal")
    
    def logout(self):
        """
        Handle the logout process when the logout button is clicked.
        """
        if not self.app.session_token:
            return
        
        verify_ssl = self.verify_ssl_var.get()
        remember_me = self.remember_var.get()
        
        # Update button state to show logout in progress
        self.logout_button.configure(text="Logging out...", state="disabled")
        self.app.root.update_idletasks()  # Force UI to update
        
        # Try to logout using the API client
        success = self.api_client.kill_session(self.app.session_token, verify_ssl)
        
        if success:
            # Logout successful
            self.status_var.set("Logged out successfully")
            self.status_label.configure(foreground=self.app.theme_manager.colors["success"])
            
            # Only clear token in memory if we're not remembering
            if not remember_me:
                self.token_var.set("")
                self.app.session_token = None
                self.app.config_manager.clear_saved_credentials()
            
            # Disable search tab and switch back to login tab
            self.app.notebook.tab(1, state="disabled")
            self.app.notebook.select(0)
        else:
            # Logout failed
            self.status_var.set("Logout failed")
            self.status_label.configure(foreground=self.app.theme_manager.colors["error"])
        
        # Save SSL setting in any case
        self.app.config_manager.save_config(
            None if not remember_me else self.app.saved_username,
            None if not remember_me else self.app.session_token,
            verify_ssl
        )
        
        # Reset button state
        self.logout_button.configure(text="Logout", state="disabled")
    
    def populate_saved_credentials(self, username):
        """
        Populate the username field with saved credentials.
        
        Args:
            username (str): The username to populate
        """
        if username:
            self.username_var.set(username)
            self.remember_var.set(True)
    
    def set_token_display(self, token):
        """
        Set the token display field.
        
        Args:
            token (str): The token to display
        """
        self.token_var.set(token)
    
    def set_login_success(self, message):
        """
        Set the status to show a successful login.
        
        Args:
            message (str): The success message to display
        """
        self.status_var.set(message)
        self.status_label.configure(foreground=self.app.theme_manager.colors["success"])
        self.logout_button.configure(state="normal")