import sys
from PySide6.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout, QLineEdit, QPushButton
from PySide6.QtCore import QTimer
from rig import Rig, RigException
from rig_utils import *

rig = None

def updateFrequency():
    global rig
    try:
        if rig is None:
            rig = Rig()
        formatted_freq = f"{int(rig.get_freq()):,}".replace(",", ".")
        label.setText(str(formatted_freq) + " MHz")
    except (OSError, RigException, ValueError):
        if rig is not None:
            try:
                rig.close()
            except OSError:
                pass
        rig = None                 
        label.setText("Radio disconnected")

def setFrequency():
    input = parse_frequency(freq_edit.text().strip())
    try:
        rig.set_freq(int(input))
    except ValueError:
        enter_label.setText("Please enter a valid frequency.")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = QWidget()
    window.setWindowTitle("KC1WNO CAT Control")
    label = QLabel("Hello, radio")
    enter_label = QLabel("Please enter a frequency:")
    freq_edit = QLineEdit()
    freq_set = QPushButton("Set")
    freq_set.clicked.connect(setFrequency)

    updateFrequency()

    layout = QVBoxLayout(window)

    layout.addWidget(label)
    layout.addWidget(enter_label)
    layout.addWidget(freq_edit)
    layout.addWidget(freq_set)

    timer = QTimer(app)
    timer.timeout.connect(updateFrequency)
    timer.start(1000)

    window.show()

    sys.exit(app.exec())