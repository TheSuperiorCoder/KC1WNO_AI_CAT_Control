import json
from pathlib import Path
from PySide6.QtCore import QStandardPaths
import shutil

from cat_control.resources.op_enums import LicenseClass

EXAMPLE_FILE = Path(__file__).parent.parent / "config.example.json"
LOCAL_CONFIG_FILE = Path(__file__).parent.parent / "config.json"


def config_path():
    folder = Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "config.json"

def load_config(path=None):
    if path is None:
        path = config_path()
    if not path.exists():
        shutil.copy(EXAMPLE_FILE, path)
    print(path)

    with open(path) as f:
        config = json.load(f)

    for key in ("callsign", "license_class", "max_power_w", "rigctld", "radio", "model"):
        if key not in config:
            raise KeyError(f"config.json is missing '{key}'. See config.example.json.")
    config["license_class"] = LicenseClass(config["license_class"])
    return config

# if __name__ == "__main__":
    #load_config()