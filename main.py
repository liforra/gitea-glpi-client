# glpi_tool.py
import tkinter as tk
from tkinter import ttk, messagebox
import json
import requests
import os
import sys

# Versuch, tomllib (Python 3.11+) zu importieren, sonst toml
try:
    import tomllib
except ImportError:
    try:
        import toml # pip install toml
    except ImportError:
        tomllib = None
        toml = None

# --- Hardcoded Default Placeholder Values ---
DEFAULT_PLACEHOLDER_GLPI_URL = "http://YOUR_GLPI_URL/apirest.php" # Offensichtlicher Platzhalter
DEFAULT_PLACEHOLDER_APP_TOKEN = "YOUR_APP_TOKEN_AS_FALLBACK"    # Offensichtlicher Platzhalter
DEFAULT_PLACEHOLDER_USER_TOKEN = "YOUR_USER_TOKEN_AS_FALLBACK"  # Offensichtlicher Platzhalter
DEFAULT_DEBUG_MODE = False

# --- Environment Variable Names ---
ENV_VAR_GLPI_URL = "GLPI_API_URL"
ENV_VAR_APP_TOKEN = "GLPI_APP_TOKEN"
ENV_VAR_USER_TOKEN = "GLPI_USER_TOKEN"
ENV_VAR_DEBUG_MODE = "GLPI_DEBUG_MODE"

# --- Global Configuration Variables ---
GLPI_URL = None
APP_TOKEN = None
USER_TOKEN = None
DEBUG_MODE = DEFAULT_DEBUG_MODE # Initialisiere mit dem Standard
CONFIG_SOURCES = {} # Speichert die Quelle jeder Konfigurationseinstellung

# --- Hilfsfunktion zum Maskieren von Tokens ---
def _mask_token(token_value, full_mask=False):
    if not token_value:
        return "NICHT GESETZT"
    if full_mask:
        return "**** (Maskiert)"
    if len(token_value) > 8:
        return f"{token_value[:4]}...{token_value[-4:]}"
    return token_value

# --- Configuration Loading Function ---
def load_configuration():
    global GLPI_URL, APP_TOKEN, USER_TOKEN, DEBUG_MODE, CONFIG_SOURCES

    if getattr(sys, 'frozen', False):
        application_path = os.path.dirname(sys.executable)
    else:
        application_path = os.path.dirname(os.path.abspath(__file__))
    config_file_path = os.path.join(application_path, "config.toml")

    # Werte aus TOML (initialisiert auf None, um "nicht vorhanden" von "leer" zu unterscheiden)
    url_from_toml, app_token_from_toml, user_token_from_toml = None, None, None
    debug_mode_from_toml = None
    
    toml_available = bool(tomllib or toml)
    toml_parsed_successfully = False

    if not toml_available:
        print("WARNUNG: Weder 'tomllib' noch 'toml' Modul gefunden. TOML-Konfiguration wird übersprungen.")
    elif os.path.exists(config_file_path):
        try:
            # print(f"Lese Konfiguration aus: {config_file_path}") # Wird später im Debug ausgegeben
            with open(config_file_path, "rb") as f_rb:
                if tomllib: config_data = tomllib.load(f_rb)
                else:
                    with open(config_file_path, "r", encoding="utf-8") as f_text:
                        config_data = toml.load(f_text)
            
            glpi_section = config_data.get("glpi", {})
            url_from_toml = glpi_section.get("url") # Bleibt None, wenn nicht im TOML
            app_token_from_toml = glpi_section.get("app_token")
            user_token_from_toml = glpi_section.get("user_token")

            debug_section = config_data.get("debug", {})
            debug_mode_from_toml = debug_section.get("debugMode") # Bleibt None, wenn nicht im TOML
            toml_parsed_successfully = True
            # print("config.toml erfolgreich gelesen.") # Wird später im Debug ausgegeben
        except Exception as e:
            print(f"FEHLER beim Parsen von config.toml: {e}. Werte aus TOML werden ignoriert.")
    # else:
        # print(f"INFO: config.toml nicht gefunden unter {config_file_path}.") # Wird später im Debug ausgegeben

    # Helper to get a config item with fallback logic
    def get_config_item(toml_val, env_var_name, hardcoded_default, item_name_for_log):
        # 1. Use TOML value if valid (not None) and not an empty string after stripping
        if toml_parsed_successfully and toml_val is not None and str(toml_val).strip():
            value = str(toml_val).strip()
            source = "config.toml"
        else:
            # 2. Try environment variable if TOML was not suitable
            env_val = os.getenv(env_var_name)
            if env_val is not None and env_val.strip():
                value = env_val.strip()
                source = "Umgebungsvariable"
            else:
                # 3. Fallback to hardcoded default
                value = hardcoded_default
                source = "Hardcoded Standard"
        CONFIG_SOURCES[item_name_for_log] = source
        return value

    # Load each item with fallback
    GLPI_URL = get_config_item(url_from_toml, ENV_VAR_GLPI_URL, DEFAULT_PLACEHOLDER_GLPI_URL, "GLPI URL")
    APP_TOKEN = get_config_item(app_token_from_toml, ENV_VAR_APP_TOKEN, DEFAULT_PLACEHOLDER_APP_TOKEN, "App Token")
    USER_TOKEN = get_config_item(user_token_from_toml, ENV_VAR_USER_TOKEN, DEFAULT_PLACEHOLDER_USER_TOKEN, "User Token")

    # Load Debug Mode (hat eine etwas andere Logik für den Boolean-Wert)
    if toml_parsed_successfully and debug_mode_from_toml is not None and isinstance(debug_mode_from_toml, bool):
        DEBUG_MODE = debug_mode_from_toml
        CONFIG_SOURCES["Debug Modus"] = "config.toml"
    else:
        env_debug_str = os.getenv(ENV_VAR_DEBUG_MODE)
        if env_debug_str is not None: # Umgebungsvariable hat Vorrang vor Hardcoded, wenn gesetzt
            DEBUG_MODE = env_debug_str.lower() in ("true", "1", "yes")
            CONFIG_SOURCES["Debug Modus"] = "Umgebungsvariable"
        else:
            DEBUG_MODE = DEFAULT_DEBUG_MODE # Hardcoded Standard
            CONFIG_SOURCES["Debug Modus"] = "Hardcoded Standard"

    if DEBUG_MODE:
        print("\n--- DEBUG: Konfigurationsdetails ---")
        print(f"  config.toml Pfad: {config_file_path} ({'Existiert' if os.path.exists(config_file_path) else 'Nicht gefunden'})")
        if not toml_available: print("  TOML Bibliothek: Nicht verfügbar")
        elif not toml_parsed_successfully and os.path.exists(config_file_path): print("  config.toml: Konnte nicht geparst werden.")
        
        print(f"  GLPI URL: '{GLPI_URL}' (Quelle: {CONFIG_SOURCES.get('GLPI URL', 'Unbekannt')})")
        print(f"  App Token: '{_mask_token(APP_TOKEN, full_mask=True)}' (Quelle: {CONFIG_SOURCES.get('App Token', 'Unbekannt')})") # Immer voll maskieren
        print(f"  User Token: '{_mask_token(USER_TOKEN)}' (Quelle: {CONFIG_SOURCES.get('User Token', 'Unbekannt')})")
        print(f"  Debug Modus: {DEBUG_MODE} (Quelle: {CONFIG_SOURCES.get('Debug Modus', 'Unbekannt')})")
        print("------------------------------------")

    # Warnung, wenn kritische Werte immer noch Platzhalter sind
    if GLPI_URL == DEFAULT_PLACEHOLDER_GLPI_URL or \
       APP_TOKEN == DEFAULT_PLACEHOLDER_APP_TOKEN or \
       USER_TOKEN == DEFAULT_PLACEHOLDER_USER_TOKEN:
        print("\nWARNUNG: Mindestens ein kritischer GLPI-Konfigurationswert (URL, App-Token oder User-Token) ist ein Platzhalter.")
        print("Bitte die Konfiguration prüfen (config.toml, Umgebungsvariablen oder Hardcoded Defaults im Skript).\n")

load_configuration()


# --- API Hilfsfunktionen (check_api_status_and_token, _get_session_token, _add_computer_to_glpi_api) ---
# Die Debug-Ausgaben hier verwenden _mask_token() für Tokens.
def check_api_status_and_token(is_gui_call=True):
    if GLPI_URL == DEFAULT_PLACEHOLDER_GLPI_URL or APP_TOKEN == DEFAULT_PLACEHOLDER_APP_TOKEN or USER_TOKEN == DEFAULT_PLACEHOLDER_USER_TOKEN:
        return "Konfiguration unvollständig (Platzhalterwerte aktiv).", "red" if is_gui_call else "ERROR_CONFIG_PLACEHOLDER"

    url = f"{GLPI_URL}/initSession"
    # Verwende die global geladenen APP_TOKEN und USER_TOKEN
    headers = {"Content-Type": "application/json", "App-Token": APP_TOKEN}
    if USER_TOKEN and USER_TOKEN != DEFAULT_PLACEHOLDER_USER_TOKEN : headers["Authorization"] = f"user_token {USER_TOKEN}"
    else: return "User Token fehlt oder ist Platzhalter.", "red" if is_gui_call else "ERROR_NO_USER_TOKEN"

    if DEBUG_MODE:
        print("\n--- DEBUG: check_api_status_and_token ---")
        print(f"Request: GET {url}")
        # Maskiere Tokens in der Header-Ausgabe
        debug_headers = headers.copy()
        if "App-Token" in debug_headers: debug_headers["App-Token"] = _mask_token(debug_headers["App-Token"], full_mask=True)
        if "Authorization" in debug_headers: debug_headers["Authorization"] = f"user_token {_mask_token(USER_TOKEN)}"
        print(f"Headers: {debug_headers}")
    # ... (Rest der Funktion bleibt gleich, aber mit korrekten globalen Tokens)
    try:
        response = requests.get(url, headers=headers, timeout=5)
        if DEBUG_MODE:
            print(f"Response Status: {response.status_code}")
            try: print(f"Response Body: {json.dumps(response.json(), indent=2)}")
            except json.JSONDecodeError: print(f"Response Body (Text): {response.text}")
        response.raise_for_status()
        if "session_token" in response.json():
            session_token_test = response.json()["session_token"]
            kill_headers = headers.copy(); kill_headers["Session-Token"] = session_token_test
            requests.get(f"{GLPI_URL}/killSession", headers=kill_headers, timeout=3) # Kill test session
            return "GLPI API erreichbar und Token gültig.", "green" if is_gui_call else "SUCCESS"
        else: return "API erreichbar, Token-Antwort unerwartet.", "orange" if is_gui_call else "WARN_UNEXPECTED_RESPONSE"
    except requests.exceptions.HTTPError as e:
        return f"API HTTP Fehler: {e.response.status_code if e.response else 'N/A'}", "red" if is_gui_call else f"ERROR_HTTP_{e.response.status_code if e.response else 'N/A'}"
    except requests.exceptions.RequestException as e:
        return f"API nicht erreichbar oder Fehler: {e}", "red" if is_gui_call else "ERROR_CONNECTION"
    except json.JSONDecodeError:
        return "API-Antwort ist kein gültiges JSON.", "orange" if is_gui_call else "WARN_INVALID_JSON"


def _get_session_token(is_gui_call=True):
    url = f"{GLPI_URL}/initSession"
    headers = {"Content-Type": "application/json", "App-Token": APP_TOKEN}
    if USER_TOKEN and USER_TOKEN != DEFAULT_PLACEHOLDER_USER_TOKEN:
        headers["Authorization"] = f"user_token {USER_TOKEN}"
    else:
        msg = "User Token nicht (korrekt) konfiguriert oder ist Platzhalter."
        if is_gui_call: messagebox.showerror("API Fehler", msg)
        return None, msg

    if DEBUG_MODE:
        print("\n--- DEBUG: _get_session_token ---")
        print(f"Request: GET {url}")
        debug_headers = headers.copy()
        if "App-Token" in debug_headers: debug_headers["App-Token"] = _mask_token(debug_headers["App-Token"], full_mask=True)
        if "Authorization" in debug_headers: debug_headers["Authorization"] = f"user_token {_mask_token(USER_TOKEN)}"
        print(f"Headers: {debug_headers}")
    # ... (Rest der Funktion bleibt gleich)
    try:
        response = requests.get(url, headers=headers)
        if DEBUG_MODE:
            print(f"Response Status: {response.status_code}")
            try: print(f"Response Body: {json.dumps(response.json(), indent=2)}")
            except json.JSONDecodeError: print(f"Response Body (Text): {response.text}")
        response.raise_for_status()
        session_data = response.json()
        if "session_token" in session_data: return session_data["session_token"], None
        else:
            msg = f"Antwort enthält keinen Session-Token. Antwort: {response.text[:200]}"
            if is_gui_call: messagebox.showerror("API Fehler", msg)
            return None, msg
    except requests.exceptions.RequestException as e:
        msg = f"Fehler bei der Authentifizierung: {e}"
        if is_gui_call: messagebox.showerror("API Fehler", msg); return None, msg
    except (KeyError, json.JSONDecodeError) as e:
        msg = f"Fehler beim Verarbeiten der Auth-Antwort: {e}. Antwort: {response.text[:200]}"
        if is_gui_call: messagebox.showerror("API Fehler", msg); return None, msg


def _add_computer_to_glpi_api(data_for_api, session_token, is_gui_call=True):
    url = f"{GLPI_URL}/Computer/"
    headers = {"Content-Type": "application/json", "Session-Token": session_token, "App-Token": APP_TOKEN}
    payload = {"input": data_for_api}

    if DEBUG_MODE:
        print("\n--- DEBUG: _add_computer_to_glpi_api ---")
        print(f"Request: POST {url}")
        debug_headers = headers.copy()
        if "App-Token" in debug_headers: debug_headers["App-Token"] = _mask_token(debug_headers["App-Token"], full_mask=True)
        if "Session-Token" in debug_headers: debug_headers["Session-Token"] = _mask_token(debug_headers["Session-Token"])
        print(f"Headers: {debug_headers}")
        try: print(f"Payload: {json.dumps(payload, indent=2, ensure_ascii=False)}")
        except Exception as e_json: print(f"Payload (Fehler beim JSON-Druck): {payload}, Error: {e_json}")
    # ... (Rest der Funktion bleibt gleich)
    try:
        response = requests.post(url, headers=headers, json=payload)
        if DEBUG_MODE:
            print(f"Response Status: {response.status_code}")
            try: print(f"Response Body: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
            except json.JSONDecodeError: print(f"Response Body (Text): {response.text}")
        response.raise_for_status()
        response_data = response.json()
        if response.status_code == 201 and "id" in response_data:
            msg = f"Computer erfolgreich hinzugefügt! ID: {response_data['id']}"
            if is_gui_call: messagebox.showinfo("Erfolg", msg)
            return True, msg, response_data.get('id')
        else:
            msg = f"Computer hinzugefügt, aber mit unerwartetem Status: {response.status_code}\n{response.text}"
            if is_gui_call: messagebox.showwarning("Warnung", msg)
            return False, msg, response.text
    except requests.exceptions.HTTPError as e:
        error_message = f"HTTP Fehler: {e.response.status_code}\n"
        error_detail_text = e.response.text
        try: error_details_json = e.response.json(); error_message += str(error_details_json)
        except ValueError: error_message += error_detail_text
        if is_gui_call: messagebox.showerror("API Fehler", error_message)
        return False, error_message, error_detail_text
    except requests.exceptions.RequestException as e:
        msg = f"Fehler beim Hinzufügen des Computers: {e}"
        if is_gui_call: messagebox.showerror("API Fehler", msg)
        return False, msg, str(e)
    finally:
        if session_token:
            kill_url = f"{GLPI_URL}/killSession"
            kill_headers = {"Session-Token": session_token, "App-Token": APP_TOKEN}
            if DEBUG_MODE:
                debug_kill_headers = kill_headers.copy()
                if "App-Token" in debug_kill_headers: debug_kill_headers["App-Token"] = _mask_token(debug_kill_headers["App-Token"], full_mask=True)
                if "Session-Token" in debug_kill_headers: debug_kill_headers["Session-Token"] = _mask_token(debug_kill_headers["Session-Token"])
                print(f"\n--- DEBUG: Killing session ---\nRequest: GET {kill_url}\nHeaders: {debug_kill_headers}")
            kill_response = requests.get(kill_url, headers=kill_headers, timeout=3)
            if DEBUG_MODE: print(f"Kill Session Response Status: {kill_response.status_code}")


# --- process_and_send_computer_data (Logik bleibt gleich) ---
def process_and_send_computer_data(input_data_dict, is_gui_call=True):
    # ... (Rest der Funktion bleibt gleich)
    status_text, status_code_or_color = check_api_status_and_token(is_gui_call=is_gui_call)
    if not ( (is_gui_call and status_code_or_color == "green") or \
             (not is_gui_call and status_code_or_color == "SUCCESS") ):
        message = f"API nicht bereit: {status_text}"
        if is_gui_call: messagebox.showerror("API Problem", message)
        return False, message, status_code_or_color

    data_for_api = {}
    gui_to_api_map = {
        "Name": "name", "Standort (ID oder Name)": "locations_id",
        "Verantwortlicher Techniker (ID oder Name)": "users_id_tech",
        "Verantwortliche Gruppe (ID oder Name)": "groups_id_tech",
        "Kontakt-Nummer": "contact_num", "Kontakt": "contact",
        "Benutzer (ID oder Name)": "users_id", "Gruppe (ID oder Name)": "groups_id",
        "Kommentare": "comment", "Mängel": "customfields_maengel_id",
        "Funktionsfähigkeit *": "customfields_funktionsfaehigkeit_id",
        "Status (ID oder Name)": "states_id",
        "Computertyp (ID oder Name)": "computertypes_id",
        "Hersteller (ID oder Name)": "manufacturers_id",
        "Modell (ID oder Name)": "computermodels_id",
        "Seriennummer": "serial", "Inventarnummer": "otherserial",
        "Netzwerk (ID oder Name)": "networks_id", "UUID": "uuid",
        "Aktualisierungsmethode (ID oder Name)": "customfields_updatemethod_id",
        "Akkugesundheit in %": "customfields_batteryhealth_id",
        "OS Name (ID oder Name)": "operatingsystems_id",
        "OS Architektur (ID oder Name)": "operatingsystemarchitectures_id",
        "OS Kernel": "os_kernel", "OS Produktkennung": "os_productid",
        "OS Firma": "os_manufacturer",
        "OS Installationsdatum (YYYY-MM-DD HH:MM:SS)": "os_installdate",
        "OS Version (ID oder Name)": "operatingsystemversions_id",
        "OS Service Pack (ID oder Name)": "operatingsystemservicepacks_id",
        "OS Edition": "os_edition", "OS Seriennummer": "os_serial",
        "OS Owner": "os_owner", "OS Host ID": "os_hostid",
        "Betriebssystem aktiviert *": "customfields_osactivated_id",
        "Touchscreen *": "customfields_touchscreen_id"
    }
    required_fields_labels = ["Name", "Funktionsfähigkeit *"]

    for label, api_field_name in gui_to_api_map.items():
        value = input_data_dict.get(label)
        if label in required_fields_labels and not value:
            message = f"Pflichtfeld '{label}' fehlt."
            if is_gui_call: messagebox.showerror("Validierungsfehler", message)
            return False, message, "VALIDATION_ERROR"
        if value is not None:
            if label == "Betriebssystem aktiviert *": data_for_api[api_field_name] = 1 if str(value).lower() == "ja" else 0
            elif label == "Touchscreen *": data_for_api[api_field_name] = 1 if str(value).lower() == "ja" else 0
            elif "_id" in api_field_name and isinstance(value, str) and value.isdigit() and value: data_for_api[api_field_name] = int(value)
            elif value: data_for_api[api_field_name] = value
    if not data_for_api.get("name"):
        message = "Das Feld 'Name' ist erforderlich und darf nicht leer sein."
        if is_gui_call: messagebox.showerror("Validierungsfehler", message)
        return False, message, "VALIDATION_ERROR_NAME"

    session_token, error_msg_token = _get_session_token(is_gui_call)
    if not session_token:
        return False, error_msg_token or "Fehler beim Holen des Session-Tokens", "AUTH_ERROR"
    return _add_computer_to_glpi_api(data_for_api, session_token, is_gui_call)


# --- GUI Klasse (GlpiApp - bleibt strukturell gleich) ---
class GlpiApp:
    # ... (Rest der Klasse bleibt gleich)
    def __init__(self, root, prefill_data=None):
        self.root = root
        root.title("Neuen Computer zu GLPI hinzufügen")
        self.prefill_data = prefill_data or {}
        self.api_status_label = ttk.Label(root, text="Prüfe API Status...", font=("Arial", 10))
        self.api_status_label.pack(pady=(5,0), padx=10, fill="x")
        self.update_api_status()
        self.entries = {}
        self.comboboxes = {}
        main_frame = ttk.LabelFrame(root, text="Hauptinformationen")
        main_frame.pack(padx=10, pady=10, fill="x")
        fields_main = {
            "Name": "PC-####", "Standort (ID oder Name)": "",
            "Verantwortlicher Techniker (ID oder Name)": "", "Verantwortliche Gruppe (ID oder Name)": "",
            "Kontakt-Nummer": "", "Kontakt": "", "Benutzer (ID oder Name)": "",
            "Gruppe (ID oder Name)": "", "Kommentare": "", "Mängel": "",
            "Funktionsfähigkeit *": "", "Status (ID oder Name)": "",
            "Computertyp (ID oder Name)": "", "Hersteller (ID oder Name)": "",
            "Modell (ID oder Name)": "", "Seriennummer": "", "Inventarnummer": "",
            "Netzwerk (ID oder Name)": "", "UUID": "",
            "Aktualisierungsmethode (ID oder Name)": "", "Akkugesundheit in %": "0",
        }
        self._create_form_elements(main_frame, fields_main, self.entries)
        self._create_combobox(main_frame, "Betriebssystem aktiviert *", ["Ja", "Nein"], "Ja", self.comboboxes)
        self._create_combobox(main_frame, "Touchscreen *", ["Nein", "Ja"], "Nein", self.comboboxes)
        os_frame = ttk.LabelFrame(root, text="Betriebssystem")
        os_frame.pack(padx=10, pady=5, fill="x")
        fields_os = {
            "OS Name (ID oder Name)": "", "OS Architektur (ID oder Name)": "",
            "OS Kernel": "", "OS Produktkennung": "", "OS Firma": "",
            "OS Installationsdatum (YYYY-MM-DD HH:MM:SS)": "",
            "OS Version (ID oder Name)": "", "OS Service Pack (ID oder Name)": "",
            "OS Edition": "", "OS Seriennummer": "", "OS Owner": "", "OS Host ID": "",
        }
        self._create_form_elements(os_frame, fields_os, self.entries)
        add_button = ttk.Button(root, text="Zu GLPI hinzufügen", command=self.submit_data_from_gui)
        add_button.pack(pady=20)

    def update_api_status(self):
        status_text, status_color = check_api_status_and_token(is_gui_call=True)
        self.api_status_label.config(text=f"API Status: {status_text}", foreground=status_color)

    def _create_form_elements(self, parent, fields, entry_dict):
        for i, (label_text, default_value_from_dict) in enumerate(fields.items()):
            current_value = self.prefill_data.get(label_text, default_value_from_dict)
            label = ttk.Label(parent, text=label_text + ":"); label.grid(row=i, column=0, padx=5, pady=2, sticky="w")
            entry = ttk.Entry(parent, width=40); entry.insert(0, current_value); entry.grid(row=i, column=1, padx=5, pady=2, sticky="ew")
            entry_dict[label_text] = entry
        parent.columnconfigure(1, weight=1)

    def _create_combobox(self, parent, label_text, values, default_value, combo_dict):
        row_index = len(parent.winfo_children()) // 2
        current_default_value = self.prefill_data.get(label_text, default_value)
        if current_default_value not in values:
            print(f"Warnung: Vorbelegter Wert '{current_default_value}' für Combobox '{label_text}' ungültig. Verwende '{default_value}'.")
            current_default_value = default_value
        label = ttk.Label(parent, text=label_text + ":"); label.grid(row=row_index, column=0, padx=5, pady=2, sticky="w")
        combo = ttk.Combobox(parent, values=values, width=38, state="readonly"); combo.set(current_default_value); combo.grid(row=row_index, column=1, padx=5, pady=2, sticky="ew")
        combo_dict[label_text] = combo

    def submit_data_from_gui(self):
        gui_data = {}
        for label, entry_widget in self.entries.items(): gui_data[label] = entry_widget.get()
        for label, combo_widget in self.comboboxes.items(): gui_data[label] = combo_widget.get()
        process_and_send_computer_data(gui_data, is_gui_call=True)
        self.update_api_status()


# --- Hauptausführungsblock ---
if __name__ == "__main__":
    print("--- GLPI Computer Tool (GUI Modus) ---")
    if DEBUG_MODE: print("DEBUG MODE IST AKTIV (siehe Konsole für Details zur Konfiguration)")

    if not (tomllib or toml):
        root_warn_toml = tk.Tk(); root_warn_toml.withdraw()
        messagebox.showerror("Abhängigkeitsfehler", "TOML Modul fehlt. Konfiguration kann nicht aus config.toml geladen werden.", parent=None)
        root_warn_toml.destroy()
        # Nicht unbedingt beenden, da ENV/Hardcoded noch funktionieren könnten, aber TOML-Funktionalität fehlt.
        print("WARNUNG: TOML Modul fehlt. config.toml wird ignoriert.")

    # Überprüfe, ob kritische Konfigurationswerte immer noch Platzhalter sind
    config_is_placeholder = (GLPI_URL == DEFAULT_PLACEHOLDER_GLPI_URL or
                             APP_TOKEN == DEFAULT_PLACEHOLDER_APP_TOKEN or
                             USER_TOKEN == DEFAULT_PLACEHOLDER_USER_TOKEN)
    if config_is_placeholder:
        root_warn_config = tk.Tk(); root_warn_config.withdraw()
        messagebox.showwarning("Konfigurationswarnung",
                               "Mindestens ein kritischer GLPI-Konfigurationswert ist ein Platzhalter.\n"
                               "Bitte config.toml, Umgebungsvariablen oder Hardcoded Defaults prüfen.",
                               parent=None)
        root_warn_config.destroy()

    main_root = tk.Tk()
    app = GlpiApp(main_root)
    main_root.mainloop()
else: # Wird ausgeführt, wenn das Skript importiert wird
    print("--- GLPI Computer Tool (Programmatischer Modus) ---")
    if DEBUG_MODE: print("DEBUG MODE IST AKTIV (siehe Konsole für Details zur Konfiguration)")
    if not (tomllib or toml): print("WARNUNG: TOML Modul fehlt. config.toml wird ignoriert.")
    config_is_placeholder = (GLPI_URL == DEFAULT_PLACEHOLDER_GLPI_URL or
                             APP_TOKEN == DEFAULT_PLACEHOLDER_APP_TOKEN or
                             USER_TOKEN == DEFAULT_PLACEHOLDER_USER_TOKEN)
    if config_is_placeholder:
        print("WARNUNG: Mindestens ein kritischer GLPI-Konfigurationswert ist ein Platzhalter. Programmatische Aufrufe könnten fehlschlagen.")