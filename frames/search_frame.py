"""
This file defines the search page UI of the application.
https://docs.python.org/3/library/tkinter.html#tkinter.ttk.Treeview
"""

import tkinter as tk
from tkinter import ttk, messagebox
from api.glpi_api import GLPIClient
from utils.logger_setup import logger

class SearchFrame:
    """
    A class representing the search page of the application.
    """
    
    def __init__(self, parent, app):
        """
        Initialize the search frame.
        
        Args:
            parent: The parent widget (notebook tab)
            app: The main application instance
        """
        # Store reference to the main app to access shared data and methods
        self.app = app
        
        # Create the frame that will contain all the search UI elements
        self.frame = ttk.Frame(parent, padding=5)
        
        # Create the search UI elements
        self._build_ui()
        
        # Create API client for search operations
        self.api_client = GLPIClient()
    
    def _build_ui(self):
        """
        Build and layout all UI elements for the search page.
        """
        # Main container with padding
        content = ttk.Frame(self.frame, padding=15)
        content.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Header section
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
        
        # Search button
        self.search_button = ttk.Button(
            search_frame, 
            text="Search", 
            command=self.search_computer,
            style="Accent.TButton" if hasattr(self.app.theme_manager, 'theme_type') and 
                                    self.app.theme_manager.theme_type == "sv_ttk" else "TButton",
            cursor="hand2"
        )
        self.search_button.pack(side="left", padx=(15, 0))
        
        # Results section header
        results_label = ttk.Label(content, text="Search Results", style='Subheader.TLabel')
        results_label.pack(anchor="w", pady=(20, 10))
        
        # Create treeview with scrollbars in a frame
        # Treeview is a widget that displays data in a tabular form
        # https://tkdocs.com/tutorial/tree.html
        results_frame = ttk.Frame(content)
        results_frame.pack(fill="both", expand=True)
        
        # Create the treeview with columns for the data we want to display
        self.results_tree = ttk.Treeview(
            results_frame, 
            columns=("name", "serial", "status", "model", "os"),
            show="headings",  # Only show the headings, not the tree structure
            height=12  # Approximate number of rows to show
        )
        
        # Define column headings (labels)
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
        # This allows scrolling through results when there are many rows
        vsb = ttk.Scrollbar(results_frame, orient="vertical", command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=vsb.set)
        
        # Add horizontal scrollbar
        # This allows scrolling horizontally if the content is wider than the view
        hsb = ttk.Scrollbar(results_frame, orient="horizontal", command=self.results_tree.xview)
        self.results_tree.configure(xscrollcommand=hsb.set)
        
        # Grid the treeview and scrollbars
        # Using grid instead of pack for this part gives more control over positioning
        self.results_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        
        # Configure grid weights to make the treeview resize with the window
        results_frame.grid_columnconfigure(0, weight=1)
        results_frame.grid_rowconfigure(0, weight=1)
    
    def search_computer(self):
        """
        Search for computers by serial number when the search button is clicked.
        """
        # Get the serial number from the input field and remove any whitespace
        serial_number = self.serial_var.get().strip()
        verify_ssl = self.app.verify_ssl
        
        # Validate input
        if not serial_number:
            messagebox.showwarning("Input Required", "Please enter a serial number to search")
            return
            
        # Validate authentication
        if not self.app.session_token:
            messagebox.showerror("Authentication Error", "You must be logged in to search")
            return
        
        # Clear previous results
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        
        # Show search in progress
        self.search_button.configure(text="Searching...", state="disabled")
        self.app.root.update_idletasks()  # Force UI to update
        
        # Perform the search using the API client
        success, result = self.api_client.search_computer(
            self.app.session_token, 
            serial_number, 
            verify_ssl
        )
        
        if success:
            # Search successful
            result_data = result
            
            if 'data' in result_data and len(result_data['data']) > 0:
                # We have results, populate the treeview
                for item in result_data['data']:
                    # Get values from the API response
                    name = item.get('1', 'N/A')
                    serial = item.get('5', 'N/A')
                    status = item.get('31', 'N/A')
                    model = item.get('40', 'N/A')
                    os = item.get('45', 'N/A')
                    
                    # Add a row to the treeview
                    self.results_tree.insert("", "end", values=(name, serial, status, model, os))
                
                # Calculate how many results we got vs total available
                total_count = result_data.get('totalcount', len(result_data['data']))
                current_count = len(result_data['data'])
                
                if total_count > current_count:
                    # There are more results than we're showing
                    messagebox.showinfo(
                        "Search Results", 
                        f"Found {current_count} results (showing first {current_count} of {total_count} total). "
                        "Consider refining your search or implementing pagination."
                    )
                else:
                    messagebox.showinfo("Search Results", f"Found {current_count} results.")
                    
                logger.info(f"Found {current_count} results (Total: {total_count})")
            else:
                # No results found
                logger.info("No results found")
                self.results_tree.insert("", "end", values=("No computers found", "N/A", "N/A", "N/A", "N/A"))
                messagebox.showinfo("Search Results", "No computers found matching the serial number.")
        else:
            # Search failed, display error
            error_msg = result
            messagebox.showerror("Search Error", error_msg)
        
        # Reset button state
        self.search_button.configure(text="Search", state="normal")