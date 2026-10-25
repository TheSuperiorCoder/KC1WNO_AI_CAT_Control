from cat_control.rules import check_if_legal
from cat_control.rig import *

class Station:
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

    def tune(self, freq_hz):
        rig = self._require_rig()
        mode, _ = rig.get_mode()
        check_if_legal(freq_hz, mode, self.license_class, self.current_power_w())
        rig.set_freq(freq_hz)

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