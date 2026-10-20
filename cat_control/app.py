import sys
from PySide6.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout, QLineEdit, QPushButton, QComboBox, QSpinBox
from PySide6.QtCore import QTimer
from rig import Rig, RigException
from rig_utils import *

rig = None

def updateDisplay():
    global rig
    try:
        if rig is None:
            rig = Rig()
        mode, passband = rig.get_mode()
        formatted_freq = f"{int(rig.get_freq()):,}".replace(",", ".")
        freq_label.setText(str(formatted_freq) + " MHz")
        mode_label.setText(f"Mode: {mode}, Passband: {passband}")
        power_label.setText(f"Power: {rig.get_power()}")
    except (OSError, RigException, ValueError):
        if rig is not None:
            try:
                rig.close()
            except OSError:
                pass
        rig = None                 
        status_label.setText("Radio disconnected!")

def setFrequency():
    input = parse_frequency(freq_edit.text().strip())
    try:
        rig.set_freq(int(input))
    except ValueError:
        status_label.setText("Please enter a valid frequency.")

def setMode(mode):               
    try:
        rig.set_mode(mode)
    except (RigException, OSError):
        status_label.setText(f"Could not set mode {mode}")

def setPower(pct):
    try:
        rig.set_power_pct(parse_power(pct/100.))
    except (RigException, OSError):
        status_label.setText(f"Could not set power {pct}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = QWidget()
    window.setWindowTitle("KC1WNO CAT Control")
    freq_label = QLabel("Hello, radio")
    mode_label = QLabel()
    power_label = QLabel()

    freq_enter_label = QLabel("Enter a frequency:")
    freq_edit = QLineEdit()
    freq_set = QPushButton("Set")

    pow_enter_label = QLabel("Enter a power:")
    pow_edit = QSpinBox()
    pow_edit.setRange(0, 100)   
    pow_edit.setSuffix(" %")
    pow_edit.setKeyboardTracking(False)

    mode_box = QComboBox()
    mode_box.addItems(["USB", "LSB", "CW", "FM", "AM", "PKTUSB"])
    status_label = QLabel()

    freq_set.clicked.connect(setFrequency)
    mode_box.textActivated.connect(setMode)
    pow_edit.valueChanged.connect(setPower)
    
    updateDisplay()

    layout = QVBoxLayout(window)
    layout.addWidget(freq_label)
    layout.addWidget(mode_label)
    layout.addWidget(power_label)

    layout.addWidget(freq_enter_label)
    layout.addWidget(freq_edit)
    layout.addWidget(freq_set)

    layout.addWidget(mode_box)

    layout.addWidget(pow_enter_label)
    layout.addWidget(pow_edit)

    layout.addWidget(status_label)

    timer = QTimer(app)
    timer.timeout.connect(updateDisplay)
    timer.start(1000)

    window.show()

    sys.exit(app.exec())