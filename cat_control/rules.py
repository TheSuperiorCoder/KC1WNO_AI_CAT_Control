import json
from pathlib import Path
from cat_control.resources.op_enums import LicenseClass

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
    if not allowed_segments:
        raise RuleViolation(f"{freq} MHz is not an amateur frequency")
    
    allowed_segments_for_class = [seg for seg in allowed_segments if op_class in seg["classes"]]
    if not allowed_segments_for_class:
        raise RuleViolation(f"Frequency {freq} MHz exceeds current operator permissions for the {op_class} class")

    allowed_modes = [seg for seg in allowed_segments_for_class if category in seg["modes"]]
    if not allowed_modes:
        raise RuleViolation(f"{mode} operation not permitted on this frequency")

    if power is not None:
        erp = power * (10 ** (antenna_gain_dbd / 10))

        allowed_power_segments = [
            seg for seg in allowed_modes
            if (seg.get("max_power_w") is None or power <= seg["max_power_w"])
            and (seg.get("max_erp_w") is None or erp <= seg["max_erp_w"])
        ]
        if not allowed_power_segments:
            raise RuleViolation(f"{power}W exceeds maximum power permitted on this frequency")

    return True
     
    
    

if __name__ == "__main__":
    check_if_legal(14074000, "CW", LicenseClass("Technician"), 100)