import socket
from rig import RigException, Rig

rig = Rig()

if __name__ == "__main__":
    rig.set_freq(2)
    print(rig.get_freq())