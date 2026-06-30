from PySide6.QtWidgets import QLabel


class PresenceIndicator(QLabel):
    COLORS = {
        "IDLE": "gray",
        "BUSY": "green",
        "ERROR": "red",
    }

    def set_presence(self, state: str):
        self.setText(f"o {state}")
        color = self.COLORS.get(state, "gray")
        self.setStyleSheet(f"color: {color}; font-weight: bold;")
