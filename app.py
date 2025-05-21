"""
This file defines the main application class that ties together all components.
https://docs.python.org/3/library/tkinter.html
"""

import tkinter as tk
from tkinter import ttk, messagebox
import traceback
import os

from utils.logger_setup import logger
from utils.config_manager import ConfigManager
from utils.theme_manager import ThemeManager
from frames.login_frame import LoginFrame
from frames.search_frame import SearchFrame
from api.glpi_api import GLPIClient
from constants import APP_NAME, WINDOW_WIDTH, WINDOW_HEIGHT

class GLPIClientApp:
    """
    The main application class that creates the window and manages all components.
    
    This class is the main entry point for the application. It:
    - Creates the main window
    - Sets up the theme and styling
    - Loads configuration
    - Creates the tab interface
    - Initializes all frames (pages)
    - Handles application shutdown
    """
    
    def __init__(self, root):
        """
        Initialize the application.
        
        Args:
            root: The Tkinter root window
        """
        # Store reference to root window
        self.root = root
        
        # Set up the window
        self.root.title(APP_NAME)
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.root.minsize(WINDOW_WIDTH, WINDOW_HEIGHT)
        
        # Create configuration manager
        self.config_manager = ConfigManager()
        
        # Initialize session data
        self.session_token = None
        self.saved_username = None
        self.verify_ssl = True
        
        # Load config if it exists
        self._load_configuration()
        
        # Set up theme and styling
        self.theme_manager = ThemeManager(root)
        
        # Register window close event
        self.root.protocol("WM_DELETE_WINDOW", self._handle_closing)
        
        # Create main container with padding
        self.main_frame = ttk.Frame(self.root, padding="20")
        self.main_frame.pack(fill="both", expand=True)
        
        # Create tab system
        self._create_tabs()
        
        # Create API client
        self.api_client = GLPIClient()
        
        # If we have a saved token, try to use it
        if self.session_token:
            self._verify_saved_token()
    
    def _load_configuration(self):
        """
        Load configuration from the config file.
        """
        username, session_token, verify_ssl = self.config_manager.load_config()
        self.saved_username = username
        self.session_token = session_token
        self.verify_ssl = verify_ssl
    
    def _create_tabs(self):
        """
        Create the tab system and initialize frame components.
        """
        # Create notebook (tab container)
        self.notebook = ttk.Notebook(self.main_frame)
        self.notebook.pack(fill="both", expand=True, pady=10)
        
        # Create login frame
        self.login_frame = LoginFrame(self.notebook, self)
        
        # Create search frame
        self.search_frame = SearchFrame(self.notebook, self)
        
        # Add frames to notebook
        self.notebook.add(self.login_frame.frame, text=" Login ")
        self.notebook.add(self.search_frame.frame, text=" Search ")
        
        # Set up initial state
        self.notebook.select(0)  # Start on login tab
        self.notebook.tab(1, state="disabled")  # Disable search tab initially
    
    def _verify_saved_token(self):
        """
        Verify if the saved token is still valid.
        """
        if not self.session_token:
            return
        
        # Try to verify the token
        if self.api_client.verify_session(self.session_token, self.verify_ssl):
            # Token is valid, update UI to reflect logged in state
            
            # Populate username field if available
            if self.saved_username:
                self.login_frame.populate_saved_credentials(self.saved_username)
            
            # Update token display and status
            self.login_frame.set_token_display(self.session_token)
            self.login_frame.set_login_success("Login successful (using saved session)!")
            
            # Enable logout button
            self.login_frame.logout_button.configure(state="normal")
            
            # Enable search tab and switch to it
            self.notebook.tab(1, state="normal")
            self.notebook.select(1)
        else:
            # Token is invalid, clear it
            self.session_token = None
            self.config_manager.clear_saved_credentials()
    
    def _handle_closing(self):
        """
        Handle window closing event.
        """
        logger.info("Application shutting down")
        
        # Always save SSL settings on exit
        self.config_manager.save_config(
            self.saved_username if hasattr(self.login_frame, 'remember_var') and 
                                   self.login_frame.remember_var.get() else None,
            self.session_token if hasattr(self.login_frame, 'remember_var') and 
                                  self.login_frame.remember_var.get() else None,
            self.login_frame.verify_ssl_var.get() if hasattr(self.login_frame, 'verify_ssl_var') else True
        )
        
        # Only log out on closing if remember me is not checked
        remember_me = hasattr(self.login_frame, 'remember_var') and self.login_frame.remember_var.get()
        
        if self.session_token and not remember_me:
            logger.info("Logging out before exit (remember me not enabled)")
            try:
                # Use direct API call for logout
                verify_ssl = self.login_frame.verify_ssl_var.get() if hasattr(self.login_frame, 'verify_ssl_var') else True
                
                if self.api_client.kill_session(self.session_token, verify_ssl):
                    logger.info("Successfully logged out on exit")
                    self.config_manager.clear_saved_credentials()
                else:
                    logger.error("Logout failed on exit")
                    self._show_logout_error()
            except Exception as e:
                logger.error(f"Error during logout on exit: {str(e)}")
                self._show_logout_error()
        elif self.session_token and remember_me:
            logger.info("Preserving session token (remember me enabled)")
        
        # Destroy the window to exit
        self.root.destroy()
    
    def _show_logout_error(self):
        """
        Show an error dialog for logout failures.
        """
        # Create a custom error dialog with copyable text
        error_window = tk.Toplevel(self.root)
        error_window.title("Logout Error")
        error_window.geometry("550x200")
        error_window.resizable(False, False)
        
        # Make sure this window stays on top and gets focus
        error_window.transient(self.root)
        error_window.grab_set()
        
        # Add error message frame
        frame = ttk.Frame(error_window, padding=20)
        frame.pack(fill="both", expand=True)
        
        # Error message
        msg_label = ttk.Label(
            frame, 
            text="Fataler Fehler beim ausloggen, bitte @liforra auf discord schreiben mit:",
            wraplength=500,
            font=("Segoe UI", 11, "bold")
        )
        msg_label.pack(pady=(0, 15))
        
        # Session token in a read-only entry for easy copying
        token_frame = ttk.Frame(frame)
        token_frame.pack(fill="x", pady=5)
        
        token_label = ttk.Label(token_frame, text="Session Kill ")
        token_label.pack(side="left")
        
        token_entry = ttk.Entry(token_frame, width=40)
        token_entry.insert(0, self.session_token)
        token_entry.configure(state="readonly")
        token_entry.pack(side="left", fill="x", expand=True, padx=5)
        
        # Copy button
        def copy_token():
            error_window.clipboard_clear()
            error_window.clipboard_append(f"Session Kill {self.session_token}")
            copy_btn.configure(text="Copied!")
            error_window.after(1500, lambda: copy_btn.configure(text="Copy to Clipboard"))
        
        copy_btn = ttk.Button(frame, text="Copy to Clipboard", command=copy_token)
        copy_btn.pack(pady=10)
        
        # Close button
        close_btn = ttk.Button(frame, text="Close", command=error_window.destroy)
        close_btn.pack(pady=(10, 0))
        
        # Select the token text automatically for easier copying
        token_entry.selection_range(0, 'end')
        error_window.focus_force()
        
        # Wait for the error window to be closed before proceeding
        self.root.wait_window(error_window)