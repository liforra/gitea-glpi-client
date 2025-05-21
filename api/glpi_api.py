"""
This file handles all communication with the GLPI API.
GLPI API documentation: https://glpi-developer-documentation.readthedocs.io/en/latest/apirest.html
"""

import requests
from utils.logger_setup import logger
from constants import API_BASE_URL, APP_TOKEN, USER_AGENT

class GLPIClient:
    """
    A class for interacting with the GLPI API.
    
    This class encapsulates all the API calls to the GLPI server, keeping
    the API interaction logic separate from the UI code.
    """
    
    def init_session(self, username, password, verify_ssl=True):
        """
        Initialize a session with the GLPI API using username and password.
        
        Args:
            username (str): The username for GLPI login
            password (str): The password for GLPI login
            verify_ssl (bool): Whether to verify SSL certificates
        
        Returns:
            tuple: (success, session_token or error_message)
                  - If successful: (True, session_token)
                  - If failed: (False, error_message)
        """
        url = f"{API_BASE_URL}/initSession"
        headers = {
            "App-Token": APP_TOKEN,
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT
        }
        
        logger.info(f"Attempting login with username: {username}")
        logger.info(f"SSL verification: {'Enabled' if verify_ssl else 'Disabled'}")
        
        try:
            # Make the API request
            # https://docs.python-requests.org/en/latest/api/#requests.request
            response = requests.get(
                url, 
                headers=headers,
                auth=(username, password),
                verify=verify_ssl
            )
            
            logger.info(f"Login response: Status code {response.status_code}")
            
            if response.status_code == 200:
                # Login successful
                session_data = response.json()
                session_token = session_data.get('session_token', 'Unknown')
                return True, session_token
            else:
                # Login failed
                error_msg = f"Login failed. Status code: {response.status_code}"
                try:
                    error_details = response.json()
                    if 'message' in error_details:
                        error_msg = error_details['message']
                except:
                    pass
                return False, error_msg
        
        except requests.exceptions.SSLError as ssl_err:
            # SSL verification error
            logger.error(f"SSL Error during login: {ssl_err}")
            return False, "SSL Error - Try disabling 'Verify SSL'"
            
        except Exception as e:
            # Any other exception
            logger.exception("Connection error during login")
            return False, f"Connection error: {str(e)}"
    
    def verify_session(self, session_token, verify_ssl=True):
        """
        Verify if a session token is still valid.
        
        Args:
            session_token (str): The session token to verify
            verify_ssl (bool): Whether to verify SSL certificates
        
        Returns:
            bool: True if the token is valid, False otherwise
        """
        url = f"{API_BASE_URL}/getFullSession"
        headers = {
            "App-Token": APP_TOKEN,
            "Content-Type": "application/json",
            "Session-Token": session_token,
            "User-Agent": USER_AGENT
        }
        
        try:
            logger.info("Verifying session token")
            
            response = requests.get(
                url,
                headers=headers,
                verify=verify_ssl
            )
            
            if response.status_code == 200:
                logger.info("Session token is valid")
                return True
            else:
                logger.info("Session token is invalid or expired")
                return False
        except Exception as e:
            logger.error(f"Error verifying token: {e}")
            return False
    
    def kill_session(self, session_token, verify_ssl=True):
        """
        End a session with the GLPI API.
        
        Args:
            session_token (str): The session token to kill
            verify_ssl (bool): Whether to verify SSL certificates
        
        Returns:
            bool: True if logout was successful, False otherwise
        """
        url = f"{API_BASE_URL}/killSession"
        headers = {
            "App-Token": APP_TOKEN,
            "Content-Type": "application/json",
            "Session-Token": session_token,
            "User-Agent": USER_AGENT
        }
        
        try:
            logger.info(f"Ending session with token: {session_token}")
            
            response = requests.get(
                url, 
                headers=headers,
                verify=verify_ssl
            )
            
            logger.info(f"Logout response: Status code {response.status_code}")
            
            if response.status_code == 200:
                logger.info("Successfully logged out")
                return True
            else:
                logger.error(f"Logout failed: Status code {response.status_code}")
                return False
        
        except Exception as e:
            logger.exception("Error during logout")
            return False
    
    def search_computer(self, session_token, serial_number, verify_ssl=True):
        """
        Search for computers by serial number.
        
        Args:
            session_token (str): The session token for authentication
            serial_number (str): The serial number to search for
            verify_ssl (bool): Whether to verify SSL certificates
        
        Returns:
            tuple: (success, data_or_error_message)
                  - If successful: (True, search_results)
                  - If failed: (False, error_message)
        """
        # Build the search URL with query parameters
        search_url = f"{API_BASE_URL}/search/Computer/?criteria[0][link]=AND&criteria[0][field]=5&criteria[0][searchtype]=contains&criteria[0][value]={serial_number}"
        
        headers = {
            "App-Token": APP_TOKEN,
            "Content-Type": "application/json",
            "Session-Token": session_token,
            "User-Agent": USER_AGENT
        }
        
        try:
            logger.info(f"Searching for computer with serial number: {serial_number}")
            
            response = requests.get(
                search_url,
                headers=headers,
                verify=verify_ssl
            )
            
            logger.info(f"Search response: Status code {response.status_code}")
            
            # 200 OK or 206 Partial Content are both successful
            if response.status_code in [200, 206]:
                result_data = response.json()
                return True, result_data
            else:
                error_msg = f"Search failed. Status code: {response.status_code}"
                try:
                    error_details = response.json()
                    if 'message' in error_details:
                        error_msg = error_details['message']
                except:
                    pass
                logger.error(f"Search failed: {error_msg}")
                return False, error_msg
                
        except Exception as e:
            logger.exception(f"Search error: {str(e)}")
            return False, f"Connection error: {str(e)}"