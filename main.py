"""
This is the main entry point for the GLPI Client application.
https://docs.python.org/3/library/__main__.html
"""

import tkinter as tk
import traceback
import sys
import os

# Try to import required modules
try:
    # Import the main application class
    from app import GLPIClientApp
    
    # Set up logging
    from utils.logger_setup import logger
    
except ImportError as e:
    # If any imports fail, we need to handle it gracefully
    print(f"Error importing required module: {e}")
    print("Attempting to install required packages...")
    
    # Try to install dependencies
    import subprocess
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "tomlkit", "requests"])
        print("Successfully installed dependencies.")
        
        # Now try importing again
        from app import GLPIClientApp
        from utils.logger_setup import logger
    except Exception as install_error:
        print(f"Failed to install dependencies: {install_error}")
        input("Press Enter to exit...")
        sys.exit(1)

def main():
    """
    Main function that starts the application.
    
    This is the entry point to the program. It:
    1. Creates the Tkinter root window
    2. Initializes the application
    3. Starts the main event loop
    """
    try:
        # Create the root window
        # Tkinter is Python's standard GUI (Graphical User Interface) toolkit
        # https://docs.python.org/3/library/tkinter.html
        root = tk.Tk()
        
        # Log application start
        logger.info("Application starting")
        
        # Create and initialize the application
        app = GLPIClientApp(root)
        
        # Start the Tkinter event loop
        # This starts the application and waits for user interactions
        root.mainloop()
        
        # After mainloop exits (window is closed)
        logger.info("Application closed")
    
    except Exception as e:
        # Handle any uncaught exceptions
        logger.critical(f"Fatal error: {e}")
        logger.critical(traceback.format_exc())
        
        # Show error in a message box if possible
        try:
            import tkinter.messagebox as msgbox
            msgbox.showerror("Fatal Error", f"The application encountered a fatal error:\n\n{e}")
        except:
            # If we can't show a message box, print to console
            print(f"FATAL ERROR: {e}")
            print(traceback.format_exc())
            input("Press Enter to exit...")
        
        # Exit with error code
        sys.exit(1)

# This is a Python idiom that ensures this code only runs when the file is executed directly,
# not when it's imported by another Python script
# https://docs.python.org/3/library/__main__.html
if __name__ == "__main__":
    main()