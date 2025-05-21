"""
This file sets up the logging system for the application.
Logging helps track what happens in the program and helps with debugging.
https://docs.python.org/3/library/logging.html
"""

import logging
import urllib3

def setup_logger():
    """
    Configure the logging system to output messages to the console.
    
    - logging: A system for tracking events in your program
    - logging.basicConfig: Sets up the basic configuration for the logging system
    - logger.info("message"): Logs information messages
    - logger.error("message"): Logs error messages
    
    Returns:
        A logger object that can be used to log messages
    """
    # Configure logging to console with timestamp, level, and message format
    logging.basicConfig(
        level=logging.INFO,  # Only show messages at INFO level or above
        format='%(asctime)s - %(levelname)s - %(message)s',  # How to format log messages
        datefmt='%Y-%m-%d %H:%M:%S'  # How to format the date/time
    )
    
    # Create a logger for this application
    logger = logging.getLogger("GLPIClient")
    
    # Suppress insecure request warnings when SSL verification is disabled
    # This prevents lots of warning messages when verify_ssl is set to False
    # https://urllib3.readthedocs.io/en/latest/advanced-usage.html#ssl-warnings
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    return logger

# Create the logger that will be imported by other modules
logger = setup_logger()