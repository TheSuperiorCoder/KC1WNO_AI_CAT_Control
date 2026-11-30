from cat_control.rules import check_if_legal, RuleViolation
from cat_control.rig import *
import re

class Station:
    FREQ = r"(\d+(?:[.,]\d+)*)"          
    
    PATTERNS = [
        (re.compile(rf"^(?:tune|go|qsy)?\s*(?:to)?\s*{FREQ}\s*(?:mhz|khz|hz)?$", re.I), "tune"),
        (re.compile(r"^(usb|lsb|cw|fm|am|pktusb)$", re.I), "mode"),
        (re.compile(r"^(\d{1,3})\s*(?:w|watts?)$", re.I), "power"),
    ]
    
    def __init__(self, rig, license_class, max_power_w=100):
        self.rig = rig
        self.license_class = license_class
        self.max_power_w = max_power_w

    def set_rig(self, rig):
        self.rig = rig

    def _require_rig(self):
        if self.rig is None:
            raise ConnectionError("Radio disconnected")
        return self.rig

    def current_power_w(self):
        return self._require_rig().get_power() * self.max_power_w

    def is_transmitting(self):
        return (self._require_rig().get_ptt() == 1)

    def tune(self, freq_hz):
        rig = self._require_rig()
        mode, _ = rig.get_mode()
        check_if_legal(freq_hz, mode, self.license_class, self.current_power_w())
        rig.set_freq(freq_hz)
    
    def try_quick_command(self, text):
        for pattern, action in self.PATTERNS:
            m = pattern.match(text.strip())
            if not m:
                continue
            if action == "tune":
                hz = parse_frequency(m.group(1))
                self.tune(hz)
                return f"Tuned to {hz / 1e6:.3f} MHz."
            if action == "mode":
                self.set_mode(m.group(1).upper())
                return f"Mode set to {m.group(1).upper()}."
        return None
    
    def set_mode(self, mode, passband=0):
        rig = self._require_rig()
        freq = rig.get_freq()
        check_if_legal(freq, mode, self.license_class, self.current_power_w())
        rig.set_mode(mode, passband)

    def set_power_pct(self, pct):
        if not 0 <= pct <= 100:
            raise ValueError(f"Power must be 0-100 %, got {pct}")
        rig = self._require_rig()
        freq = rig.get_freq()
        mode, _ = rig.get_mode()
        watts = pct / 100 * self.max_power_w
        check_if_legal(freq, mode, self.license_class, watts)
        rig.set_power_pct(pct / 100)

    def set_ptt(self, status):
        rig = self._require_rig()
        if not isinstance(status, bool):
            raise TypeError(f"{status} is not a boolean value!")
        if status:
            try:
                check_if_legal(rig.get_freq(), rig.get_mode()[0], self.license_class, self.current_power_w())
            except RuleViolation as e:
                raise RuleViolation(f"Proposed transmission is illegal: {e}")
        rig.set_ptt(int(status))

