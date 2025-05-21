import tkinter as tk
from tkinter import ttk, messagebox
import requests
import logging
import urllib3
import json
import os
import sys
import traceback
import tomlkit  # For config file handling

# Configure logging to console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Suppress insecure request warnings when SSL verification is disabled
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class GLPIClientApp(tk.Tk):
    def __init__(self):
        super().__init__()
        
        # Get the directory where the script/executable is located
        if getattr(sys, 'frozen', False):
            # Running as compiled executable (PyInstaller or Nuitka)
            app_dir = os.path.dirname(sys.executable)
        else:
            # Running as a script
            app_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Config file path - using config.toml in the app directory
        self.config_file = os.path.join(app_dir, "config.toml")
        
        # Window setup
        self.title("GLPI Client")
        self.geometry("950x680")
        self.minsize(950, 680)
        
        # Try to apply modern theme
        self.apply_modern_theme()
        
        # Define colors based on theme
        self.set_color_scheme()
        
        # Apply additional styling
        self.configure_styles()
        
        # Session token and saved credentials
        self.session_token = None
        self.saved_username = None
        
        # Load config if it exists
        self.load_config()
        
        # Register window close event
        self.protocol("WM_DELETE_WINDOW", self._handle_closing)
        
        # Create main container with padding
        self.main_frame = ttk.Frame(self, padding="20")
        self.main_frame.pack(fill="both", expand=True)
        
        # Create tab system
        self.create_tabs()
        
        # Create login page
        self.create_login_page()
        
        # Create search page
        self.create_search_page()
        
        # Set up initial state
        self.notebook.select(0)  # Start on login tab
        self.notebook.tab(1, state="disabled")  # Disable search tab initially
        
        # If we have a saved token, try to use it
        if self.session_token:
            self.verify_saved_token()
    
    def load_config(self):
        """Load configuration from TOML file"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, "r") as f:
                    config = tomlkit.parse(f.read())
                
                # Load auth info if available
                if "auth" in config:
                    self.saved_username = config["auth"].get("username")
                    self.session_token = config["auth"].get("session_token")
                    logger.info(f"Loaded saved credentials for user: {self.saved_username}")
                else:
                    logger.info("No saved credentials found in config")
                
                # Load settings if available
                if "settings" in config:
                    # We'll use this value later to set the checkbox
                    self.saved_verify_ssl = config["settings"].get("verify_ssl", True)
                    logger.info(f"Loaded SSL verification setting: {self.saved_verify_ssl}")
                else:
                    self.saved_verify_ssl = True
                    logger.info("No saved settings found, using defaults")
            else:
                logger.info("No config file found")
                self.saved_verify_ssl = True
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            self.session_token = None
            self.saved_username = None
            self.saved_verify_ssl = True
    
    def save_config(self):
        """Save configuration to TOML file"""
        try:
            # Create config structure if it doesn't exist
            if os.path.exists(self.config_file):
                with open(self.config_file, "r") as f:
                    config = tomlkit.parse(f.read())
            else:
                config = tomlkit.document()
                config["auth"] = tomlkit.table()
                config["settings"] = tomlkit.table()
            
            # Update auth info
            if "auth" not in config:
                config["auth"] = tomlkit.table()
                
            config["auth"]["username"] = self.saved_username
            config["auth"]["session_token"] = self.session_token
            
            # Update settings
            if "settings" not in config:
                config["settings"] = tomlkit.table()
                
            config["settings"]["verify_ssl"] = self.verify_ssl_var.get()
            
            # Write config file
            with open(self.config_file, "w") as f:
                f.write(tomlkit.dumps(config))
                
            logger.info(f"Saved credentials for user: {self.saved_username}")
            logger.info(f"Saved SSL verification setting: {self.verify_ssl_var.get()}")
        except Exception as e:
            logger.error(f"Error saving config: {e}")
    
    def clear_saved_credentials(self):
        """Clear saved credentials from config file"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, "r") as f:
                    config = tomlkit.parse(f.read())
                
                if "auth" in config:
                    del config["auth"]
                
                # Don't delete settings, just auth
                
                with open(self.config_file, "w") as f:
                    f.write(tomlkit.dumps(config))
                
                logger.info("Cleared saved credentials")
        except Exception as e:
            logger.error(f"Error clearing saved credentials: {e}")
    
    def verify_saved_token(self):
        """Verify if the saved token is still valid"""
        if not self.session_token:
            return
            
        verify_ssl = self.verify_ssl_var.get()
        
        url = "https://ticket.akademie-awo.de/glpi/apirest.php/getFullSession"
        headers = {
            "App-Token": "PAubgf6tfBvmkcKwrtAU9djVxM05ZZW2YulnTt6e",
            "Content-Type": "application/json",
            "Session-Token": self.session_token,
            "User-Agent": "LiforraClient/1.0 (GLPI API Client)"
        }
        
        try:
            logger.info("Verifying saved session token")
            
            response = requests.get(
                url,
                headers=headers,
                verify=verify_ssl
            )
            
            if response.status_code == 200:
                logger.info("Saved session token is valid")
                
                # Populate username field if available
                if self.saved_username:
                    self.username_var.set(self.saved_username)
                
                # Update remember me checkbox
                self.remember_var.set(True)
                
                # Update UI to reflect logged in state
                self.token_var.set(self.session_token)
                self.status_var.set("Login successful (using saved session)!")
                self.status_label.configure(foreground=self.colors["success"])
                
                self.logout_button.configure(state="normal")
                self.notebook.tab(1, state="normal")
                self.notebook.select(1)
            else:
                logger.info("Saved session token is invalid or expired")
                
                # Clear invalid token
                self.session_token = None
                self.clear_saved_credentials()
        except Exception as e:
            logger.error(f"Error verifying saved token: {e}")
            self.session_token = None
            self.clear_saved_credentials()

    def apply_modern_theme(self):
        """Try to apply a modern theme, with fallbacks"""
        try:
            # First try sv_ttk (Sun Valley theme - Windows 11 style)
            import sv_ttk
            sv_ttk.set_theme("dark")
            logger.info("Applied Sun Valley theme")
            self.theme_type = "sv_ttk"
        except Exception as e:
            # If sv_ttk not available or fails, try to use a built-in theme
            logger.info(f"Sun Valley theme not available: {e}")
            self.style = ttk.Style()
            available_themes = self.style.theme_names()
            
            preferred_themes = ["clam", "alt", "vista"]
            
            for theme in preferred_themes:
                if theme in available_themes:
                    self.style.theme_use(theme)
                    logger.info(f"Applied built-in theme: {theme}")
                    break
            else:
                logger.info(f"Using default theme: {self.style.theme_use()}")
            
            self.theme_type = "builtin"
    
    def set_color_scheme(self):
        """Set color scheme based on theme"""
        if hasattr(self, 'theme_type') and self.theme_type == "sv_ttk":
            # Colors for Sun Valley dark theme
            self.colors = {
                "fg": "#ffffff",
                "fg_dim": "#a0a0a0",
                "accent": "#60cdff",
                "accent_hover": "#3ba1ff",
                "success": "#6ccb5f",
                "error": "#ff4343",
                "warning": "#faa05a"
            }
        else:
            # Fallback colors for built-in themes
            self.colors = {
                "fg": "#000000",
                "fg_dim": "#555555",
                "accent": "#007acc",
                "accent_hover": "#005a9e",
                "success": "#28a745",
                "error": "#dc3545",
                "warning": "#ffc107"
            }
    
    def configure_styles(self):
        """Configure ttk styles"""
        self.style = ttk.Style()
        
        # Basic styles for important elements
        self.style.configure('TLabel', font=("Segoe UI", 10))
        self.style.configure('Header.TLabel', font=("Segoe UI", 18, "bold"))
        self.style.configure('Subheader.TLabel', font=("Segoe UI", 12))
        
        # Buttons with more padding
        self.style.configure('TButton', padding=(10, 6))
        self.style.configure('Accent.TButton', padding=(10, 6))
        
        # Make entries a bit larger
        self.style.configure('TEntry', font=("Segoe UI", 10))

    def create_tabs(self):
        """Create the tab system"""
        self.notebook = ttk.Notebook(self.main_frame)
        self.notebook.pack(fill="both", expand=True, pady=10)
        
        # Create frames for tabs
        self.login_frame = ttk.Frame(self.notebook, padding=5)
        self.search_frame = ttk.Frame(self.notebook, padding=5)
        
        # Add frames to notebook
        self.notebook.add(self.login_frame, text=" Login ")
        self.notebook.add(self.search_frame, text=" Search ")
        
    def create_login_page(self):
        """Create the login page"""
        # Main container with padding
        content = ttk.Frame(self.login_frame, padding=15)
        content.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Header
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
        
        # Remember me
        self.remember_var = tk.BooleanVar(value=False)
        remember_check = ttk.Checkbutton(options_frame, text="Remember me", variable=self.remember_var)
        remember_check.pack(side="left", padx=(0, 20))
        
        # Verify SSL - set from saved config if available
        self.verify_ssl_var = tk.BooleanVar(value=self.saved_verify_ssl if hasattr(self, 'saved_verify_ssl') else True)
        ssl_check = ttk.Checkbutton(options_frame, text="Verify SSL", variable=self.verify_ssl_var)
        ssl_check.pack(side="left")
        
        # Buttons
        buttons_frame = ttk.Frame(form)
        buttons_frame.pack(fill="x", pady=(0, 20))
        
        self.login_button = ttk.Button(
            buttons_frame, 
            text="Login", 
            command=self.login,
            style="Accent.TButton" if hasattr(self, 'theme_type') and self.theme_type == "sv_ttk" else "TButton",
            cursor="hand2"
        )
        self.login_button.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        self.logout_button = ttk.Button(
            buttons_frame, 
            text="Logout", 
            command=self.logout, 
            state="disabled", 
            cursor="hand2"
        )
        self.logout_button.pack(side="left", fill="x", expand=True)
        
        # Status frame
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
        
        # Set initial focus
        username_entry.focus()
        
    def create_search_page(self):
        """Create the search page"""
        content = ttk.Frame(self.search_frame, padding=15)
        content.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Header
        header = ttk.Frame(content)
        header.pack(fill="x", pady=(0, 20))
        
        title = ttk.Label(header, text="Computer Search", style='Header.TLabel')
        title.pack(pady=5)
        
        subtitle = ttk.Label(header, text="Search for computers by serial number in GLPI", style='Subheader.TLabel')
        subtitle.pack()
        
        # Search controls
        search_frame = ttk.Frame(content)
        search_frame.pack(fill="x", pady=15)
        
        serial_label = ttk.Label(search_frame, text="Serial Number:")
        serial_label.pack(side="left", padx=(0, 10))
        
        self.serial_var = tk.StringVar()
        serial_entry = ttk.Entry(search_frame, textvariable=self.serial_var, width=40)
        serial_entry.pack(side="left", ipady=2, fill="x", expand=True)
        
        self.search_button = ttk.Button(
            search_frame, 
            text="Search", 
            command=self.search_computer,
            style="Accent.TButton" if hasattr(self, 'theme_type') and self.theme_type == "sv_ttk" else "TButton",
            cursor="hand2"
        )
        self.search_button.pack(side="left", padx=(15, 0))
        
        # Results section
        results_label = ttk.Label(content, text="Search Results", style='Subheader.TLabel')
        results_label.pack(anchor="w", pady=(20, 10))
        
        # Create treeview with scrollbars in a frame
        results_frame = ttk.Frame(content)
        results_frame.pack(fill="both", expand=True)
        
        # Create the treeview with ID column removed
        self.results_tree = ttk.Treeview(
            results_frame, 
            columns=("name", "serial", "status", "model", "os"),
            show="headings", 
            height=12
        )
        
        # Define column headings (ID removed)
        self.results_tree.heading("name", text="Name", anchor="w")
        self.results_tree.heading("serial", text="Serial Number", anchor="w")
        self.results_tree.heading("status", text="Status", anchor="w")
        self.results_tree.heading("model", text="Model", anchor="w")
        self.results_tree.heading("os", text="OS", anchor="w")
        
        # Define column widths and alignment
        self.results_tree.column("name", width=180, anchor="w")
        self.results_tree.column("serial", width=130, anchor="w")
        self.results_tree.column("status", width=100, anchor="w")
        self.results_tree.column("model", width=150, anchor="w")
        self.results_tree.column("os", width=120, anchor="w")
        
        # Add vertical scrollbar
        vsb = ttk.Scrollbar(results_frame, orient="vertical", command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=vsb.set)
        
        # Add horizontal scrollbar
        hsb = ttk.Scrollbar(results_frame, orient="horizontal", command=self.results_tree.xview)
        self.results_tree.configure(xscrollcommand=hsb.set)
        
        # Grid the treeview and scrollbars
        self.results_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        
        # Configure grid weights
        results_frame.grid_columnconfigure(0, weight=1)
        results_frame.grid_rowconfigure(0, weight=1)
    
    def login(self):
        """Handle login process"""
        username = self.username_var.get()
        password = self.password_var.get()
        verify_ssl = self.verify_ssl_var.get()
        remember_me = self.remember_var.get()
        
        logger.info(f"Login attempt with username: {username}")
        logger.info(f"SSL verification: {'Enabled' if verify_ssl else 'Disabled'}")
        logger.info(f"Remember me: {'Enabled' if remember_me else 'Disabled'}")
        
        self.status_var.set("") # Clear status
        self.token_var.set("")
        self.session_token = None
        
        url = "https://ticket.akademie-awo.de/glpi/apirest.php/initSession"
        headers = {
            "App-Token": "PAubgf6tfBvmkcKwrtAU9djVxM05ZZW2YulnTt6e",
            "Content-Type": "application/json",
            "User-Agent": "LiforraClient/1.0 (GLPI API Client)"
        }
        
        try:
            self.login_button.configure(text="Logging in...", state="disabled")
            self.update_idletasks()
            
            response = requests.get(
                url, 
                headers=headers,
                auth=(username, password),
                verify=verify_ssl
            )
            
            logger.info(f"Login response: Status code {response.status_code}")
            
            if response.status_code == 200:
                session_data = response.json()
                self.session_token = session_data.get('session_token', 'Unknown')
                
                # Save credentials if remember me is checked
                if remember_me:
                    self.saved_username = username
                    self.save_config()
                else:
                    self.clear_saved_credentials()
                
                # Always save SSL setting regardless of remember me
                self.save_config()
                
                self.token_var.set(self.session_token)
                self.status_var.set("Login successful!")
                self.status_label.configure(foreground=self.colors["success"])
                
                self.logout_button.configure(state="normal")
                self.notebook.tab(1, state="normal")
                self.notebook.select(1)
            else:
                error_msg = f"Login failed. Status code: {response.status_code}"
                try:
                    error_details = response.json()
                    if 'message' in error_details:
                        error_msg = error_details['message']
                except:
                    pass
                
                self.status_var.set(error_msg)
                self.status_label.configure(foreground=self.colors["error"])
                self.logout_button.configure(state="disabled")
        
        except requests.exceptions.SSLError as ssl_err:
            self.status_var.set(f"SSL Error - Try disabling 'Verify SSL'")
            self.status_label.configure(foreground=self.colors["error"])
            logger.error(f"SSL Error during login: {ssl_err}")
            
        except Exception as e:
            self.status_var.set(f"Connection error: {str(e)}")
            self.status_label.configure(foreground=self.colors["error"])
            logger.exception("Connection error during login")
        
        finally:
            self.login_button.configure(text="Login", state="normal")
    
    def logout(self):
        """Handle logout process"""
        if not self.session_token:
            return
        
        verify_ssl = self.verify_ssl_var.get()
        remember_me = self.remember_var.get()
        
        logger.info(f"Logging out with session token: {self.session_token}")
        logger.info(f"Remember me status: {'Enabled' if remember_me else 'Disabled'}")
        
        url = "https://ticket.akademie-awo.de/glpi/apirest.php/killSession"
        headers = {
            "App-Token": "PAubgf6tfBvmkcKwrtAU9djVxM05ZZW2YulnTt6e",
            "Content-Type": "application/json",
            "Session-Token": self.session_token,
            "User-Agent": "LiforraClient/1.0 (GLPI API Client)"
        }
        
        try:
            self.logout_button.configure(text="Logging out...", state="disabled")
            self.update_idletasks()
            
            response = requests.get(
                url, 
                headers=headers,
                verify=verify_ssl
            )
            
            logger.info(f"Logout response: Status code {response.status_code}")
            
            if response.status_code == 200:
                self.status_var.set("Logged out successfully")
                self.status_label.configure(foreground=self.colors["success"])
                
                # Only clear token in memory if we're not remembering
                if not remember_me:
                    self.token_var.set("")
                    self.session_token = None
                    self.clear_saved_credentials()
                
                self.notebook.tab(1, state="disabled")
                self.notebook.select(0)
            else:
                error_msg = f"Logout failed. Status code: {response.status_code}"
                try:
                    error_details = response.json()
                    if 'message' in error_details:
                        error_msg = error_details['message']
                except:
                    pass
                
                self.status_var.set(error_msg)
                self.status_label.configure(foreground=self.colors["error"])
        
        except Exception as e:
            self.status_var.set(f"Logout error: {str(e)}")
            self.status_label.configure(foreground=self.colors["error"])
            logger.exception("Error during logout")
        
        finally:
            self.logout_button.configure(text="Logout", state="disabled")
    
    def search_computer(self):
        """Search for computers by serial number"""
        serial_number = self.serial_var.get().strip()
        verify_ssl = self.verify_ssl_var.get()
        
        if not serial_number:
            messagebox.showwarning("Input Required", "Please enter a serial number to search")
            return
            
        if not self.session_token:
            messagebox.showerror("Authentication Error", "You must be logged in to search")
            return
        
        logger.info(f"Searching for computer with serial number: {serial_number}")
        
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        
        base_url = "https://ticket.akademie-awo.de/glpi/apirest.php"
        search_url = f"{base_url}/search/Computer/?criteria[0][link]=AND&criteria[0][field]=5&criteria[0][searchtype]=contains&criteria[0][value]={serial_number}"
        
        headers = {
            "App-Token": "PAubgf6tfBvmkcKwrtAU9djVxM05ZZW2YulnTt6e",
            "Content-Type": "application/json",
            "Session-Token": self.session_token,
            "User-Agent": "LiforraClient/1.0 (GLPI API Client)"
        }
        
        try:
            self.search_button.configure(text="Searching...", state="disabled")
            self.update_idletasks()
            
            response = requests.get(
                search_url,
                headers=headers,
                verify=verify_ssl
            )
            
            logger.info(f"Search response: Status code {response.status_code}")
            
            # 200 OK or 206 Partial Content are both successful
            if response.status_code in [200, 206]:
                result_data = response.json()
                
                if 'data' in result_data and len(result_data['data']) > 0:
                    for item in result_data['data']:
                        # Only need name (computer_id removed since it's the same)
                        name = item.get('1', 'N/A')
                        serial = item.get('5', 'N/A')
                        status = item.get('31', 'N/A')
                        model = item.get('40', 'N/A')
                        os = item.get('45', 'N/A')
                        
                        self.results_tree.insert("", "end", values=(name, serial, status, model, os))
                    
                    total_count = result_data.get('totalcount', len(result_data['data']))
                    current_count = len(result_data['data'])
                    
                    if total_count > current_count:
                        messagebox.showinfo("Search Results", f"Found {current_count} results (showing first {current_count} of {total_count} total). Consider refining your search or implementing pagination.")
                    else:
                        messagebox.showinfo("Search Results", f"Found {current_count} results.")
                        
                    logger.info(f"Found {current_count} results (Total: {total_count})")
                else:
                    logger.info("No results found")
                    self.results_tree.insert("", "end", values=("No computers found", "N/A", "N/A", "N/A", "N/A"))
                    messagebox.showinfo("Search Results", "No computers found matching the serial number.")
            else:
                error_msg = f"Search failed. Status code: {response.status_code}"
                try:
                    error_details = response.json()
                    if 'message' in error_details:
                        error_msg = error_details['message']
                except:
                    pass
                    
                logger.error(f"Search failed: {error_msg}")
                messagebox.showerror("Search Error", error_msg)
                
        except Exception as e:
            logger.exception(f"Search error: {str(e)}")
            messagebox.showerror("Connection Error", str(e))
        
        finally:
            self.search_button.configure(text="Search", state="normal")
    
    def _handle_closing(self):
        """Handle window closing event"""
        logger.info("Application shutting down")
        
        # Always save SSL settings on exit
        self.save_config()
        
        # Only log out on closing if remember me is not checked
        remember_me = self.remember_var.get()
        
        if self.session_token and not remember_me:
            logger.info("Logging out before exit (remember me not enabled)")
            try:
                # Use direct API call instead of self.logout() to avoid UI updates
                verify_ssl = self.verify_ssl_var.get()
                url = "https://ticket.akademie-awo.de/glpi/apirest.php/killSession"
                headers = {
                    "App-Token": "PAubgf6tfBvmkcKwrtAU9djVxM05ZZW2YulnTt6e",
                    "Content-Type": "application/json",
                    "Session-Token": self.session_token,
                    "User-Agent": "LiforraClient/1.0 (GLPI API Client)"
                }
                
                response = requests.get(
                    url, 
                    headers=headers,
                    verify=verify_ssl
                )
                
                if response.status_code == 200:
                    logger.info("Successfully logged out on exit")
                    self.clear_saved_credentials()
                else:
                    logger.error(f"Logout failed on exit: Status code {response.status_code}")
            except Exception as e:
                logger.error(f"Error during logout on exit: {str(e)}")
                
                # Create a custom error dialog with copyable text
                error_window = tk.Toplevel(self)
                error_window.title("Logout Error")
                error_window.geometry("550x200")
                error_window.resizable(False, False)
                
                # Make sure this window stays on top and gets focus
                error_window.transient(self)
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
                self.wait_window(error_window)
        elif self.session_token and remember_me:
            logger.info("Preserving session token (remember me enabled)")
        
        self.destroy()

if __name__ == "__main__":
    try:
        # Make sure tomlkit is installed
        try:
            import tomlkit
        except ImportError:
            import subprocess
            import sys
            logger.info("Installing required dependencies...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", "tomlkit"])
            import tomlkit
        
        logger.info("Application starting")
        app = GLPIClientApp()
        app.mainloop()
        logger.info("Application closed")
    except Exception as e:
        logger.critical(f"Fatal error: {e}")
        # Show error in a message box
        import tkinter.messagebox as msgbox
        msgbox.showerror("Fatal Error", f"The application encountered a fatal error:\n\n{e}")
        # Also print to console for debugging
        traceback.print_exc()