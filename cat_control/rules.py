import json
from pathlib import Path
from cat_control.resources.op_enums import LicenseClass
import numpy as np

DATA_FILE = Path(__file__).parent.parent / "band_plans" / "privelleges.json"

class RuleViolation(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message

def load_privelleges():
    try:
        with open(DATA_FILE) as f:
            return json.load(f)
    except:
        raise json.JSONDecodeError

def check_if_legal(freq, mode, op_class, power=None, antenna_gain_dbd=0.0):
    data = load_privelleges()
    segments = data["segments"]
    category = next((cat for cat, radio_modes in data["mode_categories"].items()
                 if mode in radio_modes), None)
    if category is None:
        raise ValueError(f"Unknown mode {mode}")

    allowed_segments = [seg for seg in segments if seg["start_hz"] <= freq <= seg["end_hz"]]
    allowed_segments_for_class = [seg for seg in allowed_segments if op_class in seg["classes"]]
    allowed_modes = [seg for seg in allowed_segments_for_class if category in seg["modes"]]
    
    if not allowed_segments:
        nearest_seg = min(segments, key=lambda seg: min(abs(seg["start_hz"] - freq), abs(seg["end_hz"] - freq)))
        nearest_freq = min(max(freq, nearest_seg["start_hz"]), nearest_seg["end_hz"])
        raise RuleViolation(f"{freq} Hz is not an amateur frequency. The nearest amateur frequency is {nearest_freq/1000000:.3f} MHz")
    
    
    if not allowed_segments_for_class:
        nearest_freq = min((edge for seg in segments if op_class in seg["classes"] and category in seg["modes"] for edge in (seg["start_hz"], seg["end_hz"])), key=lambda edge: abs(edge - freq))
        raise RuleViolation(f"Frequency {freq} Hz exceeds current operator permissions for the {op_class} class. Nearest permitted frequency is {nearest_freq/1000000:.3f} MHz")

    if not allowed_modes:
        all_modes = {mode for seg in allowed_segments_for_class for mode in seg["modes"]}
        raise RuleViolation(f"{mode} operation not permitted on this frequency. Allowed modes are {all_modes}")

    if power is not None:
        erp = power * (10 ** (antenna_gain_dbd / 10))

        allowed_power_segments = [
            seg for seg in allowed_modes
            if (seg.get("max_power_w") is None or power <= seg["max_power_w"])
            and (seg.get("max_erp_w") is None or erp <= seg["max_erp_w"])
        ]
        if not allowed_power_segments:
            raise RuleViolation(f"{power}W exceeds maximum power permitted on this frequency!")

    return True
     
    
    

if __name__ == "__main__":
    check_if_legal(14074000, "CW", LicenseClass("General"), 100)