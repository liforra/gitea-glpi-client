"""
This file handles the application's visual appearance (theme, colors, styles).
https://docs.python.org/3/library/tkinter.ttk.html#styles-and-themes
"""

import tkinter.ttk as ttk
from utils.logger_setup import logger

class ThemeManager:
    """
    A class for managing the application's theme and visual styles.
    """
    
    def __init__(self, root):
        """
        Initialize the theme manager with a reference to the root window.
        
        The __init__ method is a special method in Python classes that runs when
        a new instance of the class is created. It's like the constructor in other languages.
        https://docs.python.org/3/tutorial/classes.html#class-objects
        
        Args:
            root: The main application window (Tk instance)
        """
        self.root = root
        self.style = ttk.Style()
        
        # Apply a modern theme
        self.theme_type = self.apply_modern_theme()
        
        # Set color scheme based on the theme
        self.colors = self.set_color_scheme()
        
        # Configure styles for widgets
        self.configure_styles()
    
    def apply_modern_theme(self):
        """
        Try to apply a modern theme for a better look and feel.
        First tries to use the Sun Valley theme if available, or falls back to built-in themes.
        
        Returns:
            str: The type of theme that was applied ('sv_ttk' or 'builtin')
        """
        try:
            # First try sv_ttk (Sun Valley theme - Windows 11 style)
            # https://github.com/rdbende/Sun-Valley-ttk-theme
            import sv_ttk
            sv_ttk.set_theme("dark")
            logger.info("Applied Sun Valley theme")
            return "sv_ttk"
        except Exception as e:
            # If sv_ttk not available or fails, try to use a built-in theme
            logger.info(f"Sun Valley theme not available: {e}")
            
            # Get list of available themes
            available_themes = self.style.theme_names()
            
            # Try these themes in order of preference
            preferred_themes = ["clam", "alt", "vista"]
            
            for theme in preferred_themes:
                if theme in available_themes:
                    self.style.theme_use(theme)
                    logger.info(f"Applied built-in theme: {theme}")
                    break
            else:
                # This else clause runs if the for loop completes without a break
                # (i.e., if none of the preferred themes are available)
                logger.info(f"Using default theme: {self.style.theme_use()}")
            
            return "builtin"
    
    def set_color_scheme(self):
        """
        Set color scheme based on the active theme.
        
        Returns:
            dict: A dictionary of color hex codes for the application
        """
        if self.theme_type == "sv_ttk":
            # Colors for Sun Valley dark theme
            return {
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
            return {
                "fg": "#000000",
                "fg_dim": "#555555",
                "accent": "#007acc",
                "accent_hover": "#005a9e",
                "success": "#28a745",
                "error": "#dc3545",
                "warning": "#ffc107"
            }
    
    def configure_styles(self):
        """
        Configure ttk styles for the application widgets.
        
        This method sets up custom styles that can be applied to widgets to
        give them a consistent look throughout the application.
        https://tkdocs.com/tutorial/styles.html
        """
        # Basic styles for text labels
        self.style.configure('TLabel', font=("Segoe UI", 10))
        self.style.configure('Header.TLabel', font=("Segoe UI", 18, "bold"))
        self.style.configure('Subheader.TLabel', font=("Segoe UI", 12))
        
        # Buttons with more padding for better usability
        self.style.configure('TButton', padding=(10, 6))
        self.style.configure('Accent.TButton', padding=(10, 6))
        
        # Make entries (text input fields) a bit larger
        self.style.configure('TEntry', font=("Segoe UI", 10))