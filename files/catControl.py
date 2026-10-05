import socket
from rig import RigException, Rig

rig = Rig()

if __name__ == "__main__":
    rig.set_freq(14074000)
    print(rig.get_freq())