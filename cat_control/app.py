import sys
from PySide6.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout, QLineEdit, QPushButton, QComboBox, QSpinBox
from PySide6.QtCore import QTimer
from rig import Rig, RigException
from rig_utils import *


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KC1WNO CAT Control")
        self.rig = None                    

        self._build_ui()
        self._connect_signals()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.updateDisplay)
        self.timer.start(1000)
        self.updateDisplay()
    def _build_ui(self):
        """Create widgets and layouts."""
        self.freq_label = QLabel("—")
        self.mode_label = QLabel("")
        self.power_label = QLabel("")

        self.status_label = QLabel()
        self.freq_enter_label = QLabel("Enter a frequency:")

        self.pow_enter_label = QLabel("Enter a power:")

        self.freq_edit = QLineEdit()

        self.pow_edit = QSpinBox()
        self.pow_edit.setRange(0, 100)   
        self.pow_edit.setSuffix(" %")
        self.pow_edit.setKeyboardTracking(False)
        
        self.mode_box = QComboBox()
        self.mode_box.addItems(["USB", "LSB", "CW", "FM", "AM", "PKTUSB"])
        

        layout = QVBoxLayout(self)

        layout.addWidget(self.freq_label)
        layout.addWidget(self.mode_label)
        layout.addWidget(self.power_label)
        
        layout.addWidget(self.freq_enter_label)
        layout.addWidget(self.freq_edit)
        
        layout.addWidget(self.mode_box)
        
        layout.addWidget(self.pow_enter_label)
        layout.addWidget(self.pow_edit)
        
        layout.addWidget(self.status_label)

    def _connect_signals(self):
        self.freq_edit.returnPressed.connect(self.setFrequency)
        self.mode_box.textActivated.connect(self.setMode)
        self.pow_edit.valueChanged.connect(self.setPower)

    def updateDisplay(self):
        try:
            if self.rig is None:
                self.rig = Rig()
            mode, passband = self.rig.get_mode()
            formatted_freq = f"{int(self.rig.get_freq()):,}".replace(",", ".")
            self.freq_label.setText(str(formatted_freq) + " MHz")
            self.mode_label.setText(f"Mode: {mode}, Passband: {passband}")
            self.power_label.setText(f"Power: {self.rig.get_power()}")
        except (OSError, RigException, ValueError):
            if self.rig is not None:
                try:
                    self.rig.close()
                except OSError:
                    pass
            self.rig = None                 
            self.status_label.setText("Radio disconnected!")

    def setFrequency(self):
        if self.rig == None:
            self.status_label.setText("Radio disconnected!")
        try:
            input = parse_frequency(self.freq_edit.text().strip())
            self.rig.set_freq(int(input))
        except ValueError:
            self.status_label.setText("Please enter a valid frequency.")

    def setMode(self, mode):
        if self.rig == None:
            self.status_label.setText("Radio disconnected!")               
        try:
            self.rig.set_mode(mode)
        except (RigException, OSError):
            self.status_label.setText(f"Could not set mode {mode}")
    def setPower(self, pct):
        if self.rig == None:
            self.status_label.setText("Radio disconnected!")
        try:
            self.rig.set_power_pct(parse_power(pct/100.))
        except (RigException, OSError):
            self.status_label.setText(f"Could not set power {pct}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())