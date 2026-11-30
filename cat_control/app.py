import sys
import argparse
from PySide6.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout, QLineEdit, QPushButton, QComboBox, QSpinBox, QMessageBox, QTextEdit, QPlainTextEdit, QAbstractSpinBox
from PySide6.QtCore import QTimer, QThread, QEvent, Qt
from cat_control.rig import Rig, RigException
from cat_control.rig_utils import *
from cat_control.rules import check_if_legal, RuleViolation
from cat_control.resources.op_enums import LicenseClass
from cat_control.station import Station
from cat_control.config import load_config, LOCAL_CONFIG_FILE
from cat_control.rigctld_manager import RigctldManager, RigctldError
from cat_control.agent import Agent, AgentException
from cat_control.agent_worker import AgentWorker


class MainWindow(QWidget):
    def __init__(self, config):
        super().__init__()
        
        self.config = config

        self.setWindowTitle("KC1WNO CAT Control")
        self.rig = None
        self._space_ptt = False  # True while the space bar is holding PTT

        self._build_ui()
        self._connect_signals()

        self.station = Station(self.rig, self.config['license_class'], self.config['max_power_w'])
        
        self.agent = None
        for model in (self.config["model"], self.config["fallback_model"]):
            try:
                self.agent = Agent(self.station, model)
                break
            except Exception as e:                     
                print(f"Could not start agent with {model}: {e!r}")

        if self.agent is None:
            self.status_label.setText("AI assistant unavailable. Is the Ollama app running?")
            self.chat_input.setEnabled(False)
        elif self.agent.model != self.config["model"]:
            self.status_label.setText(f"Using fallback AI model {self.agent.model}")
                    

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
        self.ptt_label = QLabel("")
        self.status_label = QLabel()
        self.freq_enter_label = QLabel("Enter a frequency:")
        self.pow_enter_label = QLabel("Enter a power:")
        self.freq_edit = QLineEdit()
        self.pow_edit = QSpinBox()
        self.mode_box = QComboBox()
        self.ptt_btn = QPushButton("PTT")
        self.chat_log = QTextEdit()
        self.chat_input = QLineEdit()

        self.elements = [
            self.welcome_label,
            self.freq_label,
            self.mode_label,
            self.power_label,
            self.ptt_label,
            self.status_label,
            self.freq_enter_label,
            self.pow_enter_label,
            self.freq_edit,
            self.pow_edit,
            self.mode_box,
            self.ptt_btn,
            self.chat_log,
            self.chat_input,
        ]

        self.pow_edit.setRange(0, 100)   
        self.pow_edit.setSuffix(" %")
        self.pow_edit.setKeyboardTracking(False)
        self.mode_box.addItems(["USB", "LSB", "CW", "FM", "AM", "PKTUSB"])
        self.chat_input.setPlaceholderText("Ask the assistant, e.g. 'Go to 14.260'")
        self.chat_log.setReadOnly(True)
        self.ptt_btn.setAutoRepeat(False)
        

        layout = QVBoxLayout(self)
        for element in self.elements:
            layout.addWidget(element)

    def _connect_signals(self):
        self.freq_edit.returnPressed.connect(self.setFrequency)
        self.mode_box.textActivated.connect(self.setMode)
        self.pow_edit.valueChanged.connect(self.setPower)
        self.chat_input.returnPressed.connect(self.sendToAgent)
        self.ptt_btn.pressed.connect(self.set_ptt)
        self.ptt_btn.released.connect(self.remove_ptt)

        QApplication.instance().installEventFilter(self)

    def _focus_is_text_entry(self):
        w = QApplication.focusWidget()
        if isinstance(w, (QTextEdit, QPlainTextEdit)):
            return not w.isReadOnly()
        return isinstance(w, (QLineEdit, QAbstractSpinBox))

    def eventFilter(self, obj, event):
        if (event.type() in (QEvent.KeyPress, QEvent.KeyRelease)
                and event.key() == Qt.Key_Space
                and self.isActiveWindow()
                and not self._focus_is_text_entry()):
            if not event.isAutoRepeat():
                if event.type() == QEvent.KeyPress and not self._space_ptt:
                    self._space_ptt = True
                    self.set_ptt()
                elif event.type() == QEvent.KeyRelease and self._space_ptt:
                    self._space_ptt = False
                    self.remove_ptt()
            return True
        return super().eventFilter(obj, event)

    def changeEvent(self, event):
        if (event.type() == QEvent.ActivationChange and not self.isActiveWindow()
                and (self._space_ptt or self.ptt_btn.isDown())):
            self._space_ptt = False
            self.remove_ptt()
        super().changeEvent(event)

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
            self.ptt_label.setText(f"PTT {'ENABLED' if bool(self.rig.get_ptt()) else 'disabled'}")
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
    def set_ptt(self): 
        try:
            self.station.set_ptt(True)
        except RuleViolation as e:
            self.status_label.setText(f"Illegal operation: {e}")
        except Exception as e:
            self.status_label.setText(f"Cannot ptt: {e}")
    def remove_ptt(self):
        try:
            self.station.set_ptt(False)
        except Exception as e:
            self.status_label.setText(f"Could not release PTT: {e}")
    
    def sendToAgent(self):
        query = self.chat_input.text().strip()
        if not query or self.agent is None:
            return
        self.chat_log.append(f"You: {query}\n")
        self.chat_input.clear()
        self.chat_input.setEnabled(False)  
        
        try:
            reply = self.station.try_quick_command(query)
        except RuleViolation as e:
            self.chat_log.append(f"⚡ Not allowed: {e}\n")
            self.chat_input.setEnabled(True)
            return
        except (ValueError, ConnectionError) as e:
            self.chat_log.append(f"⚡ Error: {e}\n")
            self.chat_input.setEnabled(True)
            return
        if reply is not None:
            self.chat_log.append(f"⚡ {reply}\n")
            self.chat_input.setEnabled(True)
            return
        
        self.agent_thread = QThread()
        self.agent_worker = AgentWorker(self.agent, query)
        self.agent_worker.moveToThread(self.agent_thread)

        self.agent_thread.started.connect(self.agent_worker.run)
        self.agent_worker.finished.connect(self.onAgentReply)
        self.agent_worker.failed.connect(self.onAgentError)
        self.agent_worker.finished.connect(self.agent_thread.quit)
        self.agent_worker.failed.connect(self.agent_thread.quit)
        self.agent_thread.finished.connect(self.agent_worker.deleteLater)
        self.agent_thread.finished.connect(self.agent_thread.deleteLater)

        self.agent_thread.start()

    def onAgentReply(self, response):
        self.chat_log.append(f"Assistant: {response}\n")
        self.chat_input.setEnabled(True)
        self.chat_input.setFocus()

    def onAgentError(self, message):
        self.chat_log.append(f"Error: {message}")
        self.chat_input.setEnabled(True)

def main():
    parser = argparse.ArgumentParser(description="KC1WNO CAT Control")
    parser.add_argument(
        "--local-config",
        action="store_true",
        help=f"Read config from {LOCAL_CONFIG_FILE} instead of the app data folder",
    )
    args, qt_args = parser.parse_known_args()

    app = QApplication([sys.argv[0]] + qt_args)
    config = load_config(LOCAL_CONFIG_FILE if args.local_config else None)

    rigctld = RigctldManager(config)
    try:
        rigctld.start()
    except RigctldError as e:
        QMessageBox.warning(None, "rigctld", str(e))
    app.aboutToQuit.connect(rigctld.stop)
    
    window = MainWindow(config)
    window.show()
    sys.exit(app.exec())
if __name__ == "__main__":
    main()