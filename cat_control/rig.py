import socket
from cat_control.rig_utils import *
from cat_control.rules import RuleViolation, check_if_legal

class RigException(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message

class Rig:
    def __init__(self, host="localhost", port=4532, timeout=2.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.f = self.sock.makefile("rw")

    def _command(self, cmd, lines=1):
        self.f.write(cmd + "\n")
        self.f.flush()
        rpt = [self.f.readline().strip() for _ in range(lines)]
        if rpt[0].startswith("RPRT") and int(rpt[0].split()[-1]) != 0 :
            raise RigException("The command failed!")
        return rpt


    def get_freq(self):
        return int(self._command("f")[0])

    def set_freq(self, hz):
        self._command(f"F {hz}")[0]

    def get_mode(self):
        mode, passband = self._command("m", 2)
        return mode, int(passband)

    def set_mode(self, mode, passband=0):
        self._command(f"M {mode} {passband}")[0:1]

    def get_power(self):
        return float(self._command("l RFPOWER")[0])
    def set_power_pct(self, pct):
        self._command(f"L RFPOWER {parse_power(pct)}")
    
    def set_power_mW(self, mW):
        self._command(f"\\mW2power {mW} {self.get_power()} {self.get_mode()}")

    def get_ptt(self):
        return int(self._command("t").split(" ")[-1])

    def set_ptt(self, status):
        self._command(f"T {status}")
        
    def close(self):
        self.sock.close()
