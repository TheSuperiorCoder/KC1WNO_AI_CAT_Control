import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path


COMMON_LOCATIONS = [
    "/opt/homebrew/bin/rigctld",   
    "/usr/local/bin/rigctld",      
    "/usr/bin/rigctld",           
]


class RigctldError(Exception):
    """rigctld could not be found or failed to start."""


def find_rigctld(configured_path=""):
    if configured_path:
        if Path(configured_path).exists():
            return configured_path
        raise RigctldError(f"rigctld not found at configured path: {configured_path}")
    for p in COMMON_LOCATIONS:
        if Path(p).exists():
            return p
    found = shutil.which("rigctld")
    if found:
        return found
    raise RigctldError("rigctld not found. Install Hamlib (brew install hamlib) "
                       "or set rigctld.path in config.json.")


def port_in_use(host, port):
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


class RigctldManager:
    def __init__(self, config):
        self.rigctld_cfg = config["rigctld"]
        self.radio_cfg = config["radio"]
        self.process = None
        self._log = None

    def build_command(self):
        exe = find_rigctld(self.rigctld_cfg.get("path", ""))
        cmd = [exe,
               "-m", str(self.radio_cfg["hamlib_model"]),
               "-T", self.rigctld_cfg["host"],
               "-t", str(self.rigctld_cfg["port"])]
        if self.radio_cfg.get("serial_port"):         
            cmd += ["-r", self.radio_cfg["serial_port"],
                    "-s", str(self.radio_cfg["baud"])]
        return cmd

    def start(self):
        if not self.rigctld_cfg.get("auto_start", True):
            return False
        host, port = self.rigctld_cfg["host"], self.rigctld_cfg["port"]
        if port_in_use(host, port):
            return False                                

        self._log = tempfile.TemporaryFile(mode="w+")
        self.process = subprocess.Popen(self.build_command(),
                                        stdout=subprocess.DEVNULL,
                                        stderr=self._log)

        deadline = time.time() + 3
        while time.time() < deadline:
            if self.process.poll() is not None:
                self._log.seek(0)
                err = self._log.read().strip().splitlines()
                err = err[-1] if err else "no details"
                self.process = None
                raise RigctldError(f"rigctld exited immediately: {err}")
            if port_in_use(host, port):
                return True
            time.sleep(0.1)
        return True                                     # still running; give it more time

    def stop(self):
        if self.process is None:
            return
        self.process.terminate()
        try:
            self.process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.process.kill()
        self.process = None