"""
This file contains constant values used throughout the application.
Constants are values that don't change during program execution.
https://docs.python.org/3/tutorial/modules.html
"""

# The API endpoint URL
# https://tools.ietf.org/html/rfc3986 (URL structure)
API_BASE_URL = "https://ticket.akademie-awo.de/glpi/apirest.php"

# API token used for authentication with the GLPI API
# https://glpi-developer-documentation.readthedocs.io/en/latest/apirest.html
APP_TOKEN = "PAubgf6tfBvmkcKwrtAU9djVxM05ZZW2YulnTt6e"

# The User-Agent header sent with HTTP requests
# https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/User-Agent
USER_AGENT = "LiforraClient/1.0 (GLPI API Client)"

# Application display name
APP_NAME = "GLPI Client"

# Application window size
WINDOW_WIDTH = 950
WINDOW_HEIGHT = 680

# Configuration file name
CONFIG_FILENAME = "config.toml"