"""
This file handles the configuration file management for the application.
The configuration file stores settings like username, session token, and SSL verification preference.
https://github.com/sdispater/tomlkit (TOML file format library)
"""

import os
import sys
import tomlkit
from utils.logger_setup import logger
from constants import CONFIG_FILENAME

def get_app_directory():
    """
    Determine the directory where the application is running from.
    
    This is needed to find the location to store the config file:
    - If running as an executable (compiled with PyInstaller or Nuitka),
      use the directory of the executable
    - If running as a script, use the directory of the script
    
    Returns:
        str: The absolute path to the application directory
    """
    # sys.frozen is a special attribute set by PyInstaller or Nuitka when compiling
    # https://pyinstaller.readthedocs.io/en/stable/runtime-information.html
    if getattr(sys, 'frozen', False):
        # Running as compiled executable (PyInstaller or Nuitka)
        app_dir = os.path.dirname(sys.executable)
    else:
        # Running as a script
        # __file__ is a special variable containing the path of the current script
        # https://docs.python.org/3/reference/datamodel.html#the-standard-type-hierarchy
        app_dir = os.path.dirname(os.path.abspath(__file__))
        # Move up to the parent directory (from utils to the app root)
        app_dir = os.path.dirname(app_dir)
    
    return app_dir

def get_config_path():
    """
    Get the full path to the configuration file.
    
    Returns:
        str: The absolute path to the config file
    """
    # Combine the application directory with the config filename
    return os.path.join(get_app_directory(), CONFIG_FILENAME)

class ConfigManager:
    """
    A class for handling the loading and saving of configuration settings.
    
    A class is like a blueprint for creating objects. It groups related data and functions together.
    https://docs.python.org/3/tutorial/classes.html
    
    This class has methods (functions) to:
    - Load settings from the config file
    - Save settings to the config file
    - Clear saved credentials
    """
    
    def load_config(self):
        """
        Load configuration from TOML file.
        
        TOML is a simple configuration file format (similar to INI files but more modern).
        https://toml.io/en/
        
        Returns:
            tuple: (username, session_token, verify_ssl) loaded from config file,
                   or (None, None, True) if no config exists or error occurs
        """
        config_path = get_config_path()
        username = None
        session_token = None
        verify_ssl = True
        
        try:
            # Check if the config file exists before trying to read it
            if os.path.exists(config_path):
                # Open the file in read mode
                with open(config_path, "r") as f:
                    # Parse the TOML content
                    config = tomlkit.parse(f.read())
                
                # Load auth info if available in the config
                if "auth" in config:
                    username = config["auth"].get("username")
                    session_token = config["auth"].get("session_token")
                    logger.info(f"Loaded saved credentials for user: {username}")
                else:
                    logger.info("No saved credentials found in config")
                
                # Load settings if available
                if "settings" in config:
                    verify_ssl = config["settings"].get("verify_ssl", True)
                    logger.info(f"Loaded SSL verification setting: {verify_ssl}")
                else:
                    logger.info("No saved settings found, using defaults")
            else:
                logger.info("No config file found")
        except Exception as e:
            # If anything goes wrong, log the error and return default values
            logger.error(f"Error loading config: {e}")
        
        return username, session_token, verify_ssl
    
    def save_config(self, username, session_token, verify_ssl):
        """
        Save configuration to TOML file.
        
        Args:
            username (str): The username to save
            session_token (str): The session token to save
            verify_ssl (bool): Whether to verify SSL certificates
        """
        config_path = get_config_path()
        
        try:
            # Create config structure if it doesn't exist
            if os.path.exists(config_path):
                with open(config_path, "r") as f:
                    config = tomlkit.parse(f.read())
            else:
                # Create a new TOML document
                config = tomlkit.document()
                # Add sections to the document
                config["auth"] = tomlkit.table()
                config["settings"] = tomlkit.table()
            
            # Update auth info (if provided)
            if "auth" not in config:
                config["auth"] = tomlkit.table()
            
            if username is not None:
                config["auth"]["username"] = username
            if session_token is not None:
                config["auth"]["session_token"] = session_token
            
            # Update settings
            if "settings" not in config:
                config["settings"] = tomlkit.table()
            
            config["settings"]["verify_ssl"] = verify_ssl
            
            # Write config file
            with open(config_path, "w") as f:
                f.write(tomlkit.dumps(config))
            
            logger.info(f"Saved configuration successfully")
        except Exception as e:
            logger.error(f"Error saving config: {e}")
    
    def clear_saved_credentials(self):
        """
        Clear only the saved credentials (username and token) from the config file,
        while preserving other settings like verify_ssl.
        """
        config_path = get_config_path()
        
        try:
            if os.path.exists(config_path):
                with open(config_path, "r") as f:
                    config = tomlkit.parse(f.read())
                
                # Remove only the auth section
                if "auth" in config:
                    del config["auth"]
                
                # Write back the modified config
                with open(config_path, "w") as f:
                    f.write(tomlkit.dumps(config))
                
                logger.info("Cleared saved credentials")
        except Exception as e:
            logger.error(f"Error clearing saved credentials: {e}")