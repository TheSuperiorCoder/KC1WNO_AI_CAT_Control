import sys
from PySide6.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout, QLineEdit, QPushButton, QComboBox, QSpinBox, QMessageBox
from PySide6.QtCore import QTimer
from cat_control.rig import Rig, RigException
from cat_control.rig_utils import *
from cat_control.rules import check_if_legal, RuleViolation
from cat_control.resources.op_enums import LicenseClass
from cat_control.station import Station
from cat_control.config import load_config
from cat_control.rigctld_manager import RigctldManager, RigctldError


class MainWindow(QWidget):
    def __init__(self, config):
        super().__init__()
        
        self.config = config

        self.setWindowTitle("KC1WNO CAT Control")
        self.rig = None                   

        self.station = Station(self.rig, self.config['license_class'], self.config['max_power_w']) 

        self._build_ui()
        self._connect_signals()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.updateDisplay)
        self.timer.start(1000)
        self.updateDisplay()
    def _build_ui(self):
        """Create widgets and layouts."""
        self.welcome_label = QLabel(f"Welcome, {self.config['callsign']}! You are currently a {self.config['license_class']} class licensee.")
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

        layout.addWidget(self.welcome_label)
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
                r = self.config['rigctld']
                self.rig = Rig(r['host'], r['port'], r['timeout'])
                self.station.set_rig(self.rig)
                self.status_label.setText("")
            mode, passband = self.rig.get_mode()
            formatted_freq = f"{int(self.rig.get_freq()):,}".replace(",", ".")
            self.freq_label.setText(str(formatted_freq) + " MHz")
            self.mode_label.setText(f"Mode: {mode}, Passband: {passband}")
            self.power_label.setText(f"Power: {self.station.current_power_w():.0f} W")
        except (OSError):
            if self.rig is not None:
                try:
                    self.rig.close()
                except OSError:
                    pass
            self.rig = None
            self.station.set_rig(None)                 
            self.status_label.setText("Radio disconnected!")
        except (RigException, ValueError) as e:
            self.status_label.setText(f"Error: {e}")

    def setFrequency(self):
        try:
            input = parse_frequency(self.freq_edit.text().strip())
            self.station.tune(int(input))
            self.status_label.setText("")
        except ValueError:
            self.status_label.setText("Please enter a valid frequency.")
        except RuleViolation as e:
            self.status_label.setText(f"Operation not permitted: {e}")
        except ConnectionError:
            self.status_label.setText("Radio disconnected!")
        except (RigException, OSError):
            self.status_label.setText(f"Could not set frequency {input}.")

    def revert_mode_box(self):
        if self.rig is not None:
            try:
                mode, _ = self.rig.get_mode()
                self.mode_box.setCurrentText(mode)
            except (RigException, OSError):
                pass

    def setMode(self, mode):           
        try:
            self.station.set_mode(mode)
            self.status_label.setText("")
        except RuleViolation as e:
            self.status_label.setText(f"Operation not permitted: {e}")
            self.revert_mode_box()
        except ConnectionError:
            self.status_label.setText("Radio disconnected!")
        except (RigException, OSError):
            self.status_label.setText(f"Could not set mode {mode}")
            self.revert_mode_box()
    def setPower(self, pct):
        try:
            self.station.set_power_pct((pct))
            self.status_label.setText("")
        except RuleViolation as e:
            self.status_label.setText(f"Operation not permitted: {e}")
        except ConnectionError:
            self.status_label.setText("Radio disconnected!")
        except (RigException, OSError):
            self.status_label.setText(f"Could not set power {pct}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    config = load_config()

    rigctld = RigctldManager(config)
    try:
        rigctld.start()
    except RigctldError as e:
        QMessageBox.warning(None, "rigctld", str(e))
    app.aboutToQuit.connect(rigctld.stop)
    
    window = MainWindow(config)
    window.show()
    sys.exit(app.exec())