"""
export_panel.py
Panneau droit : EXPORT POOL
Liste des sons générés avec preview, ouverture dossier.
"""

import os
from pathlib import Path
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QAbstractItemView,
)
from PyQt6.QtCore import Qt, pyqtSignal
import sounddevice as sd
import soundfile as sf


class ExportPanel(QFrame):
    """Panneau EXPORT POOL."""

    def __init__(self, export_dir: str, parent=None):
        super().__init__(parent)
        self.export_dir = export_dir
        self.setObjectName("panel")
        self._files: list[str] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Titre
        title = QLabel("💾  EXPORT POOL")
        title.setObjectName("section_title")
        layout.addWidget(title)

        # Compteur
        self.lbl_count = QLabel("0 fichier(s)")
        self.lbl_count.setStyleSheet("color: #6666aa; font-size: 10px;")
        layout.addWidget(self.lbl_count)

        # Liste
        self.list_widget = QListWidget()
        self.list_widget.setAlternatingRowColors(True)
        self.list_widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.list_widget.itemClicked.connect(self._preview_item)
        layout.addWidget(self.list_widget, stretch=1)

        # Hint quand vide
        self.hint_label = QLabel("Aucun son généré\npour l'instant…")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_label.setStyleSheet("color: #2a2a42; font-size: 12px;")
        layout.addWidget(self.hint_label)

        # Boutons
        row1 = QHBoxLayout()
        self.btn_play = QPushButton("▶ Preview")
        self.btn_play.setObjectName("btn_play")
        self.btn_play.clicked.connect(self._preview)
        row1.addWidget(self.btn_play)

        self.btn_stop = QPushButton("⏹ Stop")
        self.btn_stop.setObjectName("btn_danger")
        self.btn_stop.clicked.connect(lambda: sd.stop())
        row1.addWidget(self.btn_stop)

        layout.addLayout(row1)

        row2 = QHBoxLayout()
        self.btn_open = QPushButton("📂 Ouvrir dossier")
        self.btn_open.clicked.connect(self._open_folder)
        row2.addWidget(self.btn_open)
        layout.addLayout(row2)

        self.btn_clear = QPushButton("🗑 Vider la liste")
        self.btn_clear.setObjectName("btn_danger")
        self.btn_clear.clicked.connect(self._clear)
        layout.addWidget(self.btn_clear)

        self._update_hint()

    def _update_hint(self):
        has_files = len(self._files) > 0
        self.hint_label.setVisible(not has_files)
        self.lbl_count.setText(f"{len(self._files)} fichier(s)")

    def add_file(self, path: str):
        """Ajoute un fichier au pool d'export."""
        if path not in self._files:
            self._files.append(path)
        name = Path(path).name
        item = QListWidgetItem(f"🔊 {name}")
        item.setData(Qt.ItemDataRole.UserRole, path)
        item.setToolTip(path)
        self.list_widget.addItem(item)
        self.list_widget.scrollToBottom()
        self._update_hint()

    def _preview(self):
        item = self.list_widget.currentItem()
        if not item and self.list_widget.count() > 0:
            item = self.list_widget.item(self.list_widget.count() - 1)
        if item:
            self._preview_item(item)

    def _preview_item(self, item):
        if not item:
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        try:
            data, sr = sf.read(path, always_2d=False)
            sd.stop()
            sd.play(data, sr)
        except Exception:
            pass

    def _open_folder(self):
        import subprocess
        folder = os.path.abspath(self.export_dir)
        os.makedirs(folder, exist_ok=True)
        subprocess.Popen(["explorer", folder])

    def _clear(self):
        self._files.clear()
        self.list_widget.clear()
        sd.stop()
        self._update_hint()

    def get_files(self) -> list[str]:
        return list(self._files)
