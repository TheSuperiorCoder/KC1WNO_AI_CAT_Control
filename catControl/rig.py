import socket

class RigException(Exception):
    """Raises an exception"""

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
        return self._command("f")[0]

    def set_freq(self, hz):
        self._command(f"F {hz}")[0]

    def get_mode(self):
        return self._command("m", 2)

    def set_mode(self, mode, passband=0):
        self._command(f"M {mode} {passband}")[0:1]
        
    def close(self):
        self.sock.close()
