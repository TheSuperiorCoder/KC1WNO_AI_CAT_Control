from PySide6.QtCore import QObject, Signal

class AgentWorker(QObject):
    finished = Signal(str)
    failed = Signal(str)

    def __init__(self, agent, query):
        super().__init__()
        self.agent = agent
        self.query = query

    def run(self):
        try:
            self.finished.emit(self.agent.ask(self.query))
        except Exception as e:
            self.failed.emit(str(e))