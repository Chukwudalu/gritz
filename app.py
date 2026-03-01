import sys
import random
import datetime
from PySide6.QtWidgets import (QApplication, QGraphicsView, QGraphicsScene, 
                             QGraphicsRectItem, QGraphicsDropShadowEffect, 
                             QWidget, QHBoxLayout, QVBoxLayout, QLabel, 
                             QPushButton, QFrame, QPlainTextEdit)
from PySide6.QtCore import Qt, Signal, QObject, Slot
from PySide6.QtGui import QColor, QBrush, QPen, QFont, QPainter

class AppConfig:
    COLOR_PRIMARY = "#00FFCC"
    COLOR_BG = "#121212"
    GRID_RES = (15, 12)
    CELL_DIM = 45

class Relay(QObject):
    stdout = Signal(str)

class NodeSprite(QGraphicsRectItem):
    def __init__(self, color_hex):
        size = AppConfig.CELL_DIM - 6
        super().__init__(0, 0, size, size)
        
        self.setBrush(QBrush(QColor(color_hex)))
        self.setPen(QPen(QColor(255, 255, 255, 40), 1))
        
        fx = QGraphicsDropShadowEffect()
        fx.setBlurRadius(20)
        fx.setColor(QColor(color_hex))
        fx.setOffset(0)
        self.setGraphicsEffect(fx)
        
        self.gx, self.gy = 0, 0

    def refresh(self):
        self.setPos(self.gx * AppConfig.CELL_DIM + 3, 
                    self.gy * AppConfig.CELL_DIM + 3)

class SceneViewport(QGraphicsView):
    def __init__(self, relay):
        super().__init__()
        self.relay = relay
        self.setFocusPolicy(Qt.StrongFocus)
        self.setRenderHint(QPainter.Antialiasing)
        self.setFrameStyle(QFrame.NoFrame)
        
        self._init_context()
        self.player = NodeSprite(AppConfig.COLOR_PRIMARY)
        self.target = NodeSprite("#FF0055")
        
        self.scene.addItem(self.player)
        self.scene.addItem(self.target)
        self.reset_coordinates()

    def _init_context(self):
        w, h = AppConfig.GRID_RES
        cs = AppConfig.CELL_DIM
        self.scene = QGraphicsScene(0, 0, w * cs, h * cs)
        self.setScene(self.scene)
        self.setBackgroundBrush(QBrush(QColor(AppConfig.COLOR_BG)))
        
        grid_pen = QPen(QColor(35, 35, 35), 1)
        for x in range(0, int(self.scene.width()) + 1, cs):
            self.scene.addLine(x, 0, x, self.scene.height(), grid_pen)
        for y in range(0, int(self.scene.height()) + 1, cs):
            self.scene.addLine(0, y, self.scene.width(), y, grid_pen)

    def reset_coordinates(self):
        self.player.gx, self.player.gy = 0, 0
        self.target.gx, self.target.gy = 10, 8
        self.player.refresh()
        self.target.refresh()
        self.setFocus()

    def keyPressEvent(self, event):
        input_map = {
            Qt.Key_W: (0, -1), Qt.Key_S: (0, 1), 
            Qt.Key_A: (-1, 0), Qt.Key_D: (1, 0)
        }
        
        if event.key() not in input_map:
            return

        dx, dy = input_map[event.key()]
        cols, rows = AppConfig.GRID_RES
        
        self.player.gx = max(0, min(cols - 1, self.player.gx + dx))
        self.player.gy = max(0, min(rows - 1, self.player.gy + dy))
        self.player.refresh()
        
        if random.random() > 0.8:
            self.target.gx = max(0, min(cols - 1, self.target.gx + random.choice([-1, 1])))
            self.target.refresh()

        if (self.player.gx, self.player.gy) == (self.target.gx, self.target.gy):
            self.relay.stdout.emit("Collision Detected.")
            self.target.gx = random.randint(0, cols - 1)
            self.target.gy = random.randint(0, rows - 1)
            self.target.refresh()

    def mousePressEvent(self, event):
        self.setFocus()
        super().mousePressEvent(event)

class Controller(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Node Manager v1.0")
        self.resize(1100, 750)
        self.setStyleSheet(f"background: {AppConfig.COLOR_BG}; color: #eee;")
        
        self.relay = Relay()
        self._build_ui()
        
        self.relay.stdout.connect(self.log_to_console)
        self.relay.stdout.emit("UI generated.")

    def _build_ui(self):
        layout = QHBoxLayout(self)
        sidebar = QVBoxLayout()
        
        header = QLabel("ENGINE LOG")
        header.setFont(QFont("Consolas", 20, QFont.Bold))
        header.setStyleSheet(f"color: {AppConfig.COLOR_PRIMARY};")
        
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setStyleSheet("background: #000; color: #00FFCC; font-family: 'Courier New';")
        
        btn_action = QPushButton("REINITIALIZE")
        btn_action.setMinimumHeight(40)
        btn_action.clicked.connect(lambda: self.view.reset_coordinates())
        
        sidebar.addWidget(header)
        sidebar.addWidget(self.console)
        sidebar.addWidget(btn_action)
        
        self.view = SceneViewport(self.relay)
        layout.addLayout(sidebar, 1)
        layout.addWidget(self.view, 3)

    @Slot(str)
    def log_to_console(self, msg):
        stamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.console.appendPlainText(f"[{stamp}] {msg}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    ctrl = Controller()
    ctrl.show()
    sys.exit(app.exec())