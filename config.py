import json
import os

CONFIG_FILE = "mux_config.json"

MANUAL_OVERRIDES = {
    "maiandra gd": "maian", "fnmaiandra gd": "maian",
    "britannic bold": "britanic", "brush strokes": "brush",
    "wc xxxplicit bta": "wc_xxxplicit", "angie": "angie",
    "komika axis": "komikax", "a-otf folk pro m": "folk",
    "arial": "arial", "verdana": "verdana",
    "casinohand": "casino", "casino hand": "casino",
    "fot-hummingstden-b": "humming", "malgun gothic": "malgun",
    "fngandhi sans": "gandhisans", "bahnschrift condensed": "bahnschrift"
}

def load_config():
    default = {
        "MKVMERGE_EXE": "mkvmerge", "MKVEXTRACT_EXE": "mkvextract",
        "INPUT_DIR": "", "SUBS_DIR": "", "OUTPUT_DIR": "",
        "EXTRA_FONT_DIRS": [], "NAMING_SCHEME": "{original}"
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                loaded = json.load(f)
                for k, v in default.items(): 
                    if k not in loaded: loaded[k] = v
                return loaded
        except: return default
    return default

def save_config(config):
    with open(CONFIG_FILE, 'w') as f: json.dump(config, f, indent=4)