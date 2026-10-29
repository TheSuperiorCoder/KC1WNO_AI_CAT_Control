import json
from pathlib import Path

from cat_control.resources.op_enums import LicenseClass

CONFIG_FILE = Path(__file__).parent.parent / "config.json"

def load_config(path=CONFIG_FILE):
    with open(path) as f:
        return json.load(f)
    for key in ("callsign", "license_class", "max_power_w", "rigctld", "radio", "model"):
        if key not in config:
            raise KeyError(f"config.json is missing '{key}'. See config.example.json.")
    config["license_class"] = LicenseClass(config["license_class"])
    return config