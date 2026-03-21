"""
main.py — Point d'entrée de CDP RandomFX
Lance l'application Qt et charge la config.
"""

import sys
import json
import os
from pathlib import Path

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon

# Ajouter le dossier racine au PYTHONPATH
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from ui.main_window import MainWindow

CONFIG_PATH = ROOT / "config.json"


def load_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "cdp_path": "C:/CDP8/bin",
        "output_dir": str(ROOT / "exports"),
        "temp_dir": str(ROOT / "temp"),
        "samplerate": 44100,
    }


def load_stylesheet(app: QApplication) -> str:
    qss_path = ROOT / "ui" / "styles.qss"
    if qss_path.exists():
        with open(qss_path, encoding="utf-8") as f:
            return f.read()
    return ""


def main():
    # High DPI
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("CDP RandomFX")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("CDP RandomFX")

    # Police globale
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    # Style
    stylesheet = load_stylesheet(app)
    if stylesheet:
        app.setStyleSheet(stylesheet)

    # Config
    config = load_config()

    # Créer les dossiers nécessaires
    for d in [config.get("output_dir", "exports"), config.get("temp_dir", "temp")]:
        os.makedirs(d, exist_ok=True)

    # Fenêtre principale
    window = MainWindow(config)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
