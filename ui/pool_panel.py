"""
pool_panel.py
Panneau gauche : INPUT POOL
Drag & drop de fichiers audio + import + génération de sons source.
"""

import os
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QFileDialog, QDialog,
    QComboBox, QSlider, QDialogButtonBox, QFormLayout,
    QDoubleSpinBox, QAbstractItemView, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal, QUrl, QMimeData
from PyQt6.QtGui import QColor, QDrag
import sounddevice as sd
import soundfile as sf

from core.sound_generator import GENERATOR_LABELS, GENERATOR_PARAMS, generate_sound


class GenerateDialog(QDialog):
    """Mini-dialogue de génération de sons source."""

    def __init__(self, output_dir: str, parent=None):
        super().__init__(parent)
        self.output_dir = output_dir
        self.generated_path = None
        self.setWindowTitle("Générer un son source")
        self.setMinimumWidth(380)
        self.setStyleSheet(parent.styleSheet() if parent else "")

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Titre
        title = QLabel("🎵 GÉNÉRATION SONORE")
        title.setObjectName("section_title")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(8)

        # Type de son
        self.combo_type = QComboBox()
        for key, label in GENERATOR_LABELS.items():
            self.combo_type.addItem(label, key)
        form.addRow("Type :", self.combo_type)

        # Durée
        self.spin_dur = QDoubleSpinBox()
        self.spin_dur.setRange(0.1, 30.0)
        self.spin_dur.setValue(2.0)
        self.spin_dur.setSuffix(" s")
        self.spin_dur.setSingleStep(0.5)
        form.addRow("Durée :", self.spin_dur)

        layout.addLayout(form)

        # Paramètres dynamiques
        self.param_form = QFormLayout()
        self.param_form.setSpacing(6)
        layout.addLayout(self.param_form)

        self.combo_type.currentIndexChanged.connect(self._refresh_params)
        self._refresh_params()

        # Boutons
        btn_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btn_box.accepted.connect(self._generate)
        btn_box.rejected.connect(self.reject)
        btn_box.button(QDialogButtonBox.StandardButton.Ok).setText("🎉 Générer & Ajouter")
        layout.addWidget(btn_box)

    def _refresh_params(self):
        # Vider les anciens param widgets
        while self.param_form.rowCount():
            self.param_form.removeRow(0)
        self._param_spins = {}
        key = self.combo_type.currentData()
        params = GENERATOR_PARAMS.get(key, [])
        for p in params:
            spin = QDoubleSpinBox()
            spin.setRange(p["min"], p["max"])
            spin.setValue(p["default"])
            spin.setSingleStep((p["max"] - p["min"]) / 50)
            self.param_form.addRow(p["label"] + " :", spin)
            self._param_spins[p["name"]] = spin

    def _generate(self):
        key = self.combo_type.currentData()
        dur = self.spin_dur.value()
        kwargs = {name: spin.value() for name, spin in self._param_spins.items()}
        try:
            path = generate_sound(key, dur, self.output_dir, **kwargs)
            self.generated_path = path
            self.accept()
        except Exception as e:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Erreur", str(e))


class AudioDropList(QListWidget):
    """QListWidget avec support drag & drop de fichiers audio."""
    files_dropped = pyqtSignal(list)  # liste de chemins

    SUPPORTED_EXT = {".wav", ".aif", ".aiff", ".flac", ".ogg"}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DropOnly)
        self.setAlternatingRowColors(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = []
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            ext = os.path.splitext(path)[1].lower()
            if ext in self.SUPPORTED_EXT:
                paths.append(path)
        if paths:
            self.files_dropped.emit(paths)
        event.acceptProposedAction()


class PoolPanel(QFrame):
    """Panneau INPUT POOL complet."""
    files_changed = pyqtSignal(list)  # liste complète des chemins

    def __init__(self, output_dir: str, parent=None):
        super().__init__(parent)
        self.output_dir = output_dir
        self.setObjectName("panel")
        self._files: list[str] = []
        self._playing = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Titre
        title = QLabel("📂  INPUT POOL")
        title.setObjectName("section_title")
        layout.addWidget(title)

        # Zone drag & drop
        self.list_widget = AudioDropList()
        self.list_widget.files_dropped.connect(self._add_files)
        self.list_widget.itemClicked.connect(self._preview_item)
        self.list_widget.setToolTip("Glissez des fichiers audio WAV ici")
        layout.addWidget(self.list_widget, stretch=1)

        # Hint text overlay quand vide
        self.hint_label = QLabel("⬇  Glissez des fichiers WAV\nou utilisez Importer / Générer")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_label.setStyleSheet("color: #3a3a5e; font-size: 12px;")
        layout.addWidget(self.hint_label)

        # Boutons
        btn_row1 = QHBoxLayout()
        self.btn_import = QPushButton("📁 Importer")
        self.btn_import.setObjectName("btn_primary")
        self.btn_import.clicked.connect(self._import_files)
        btn_row1.addWidget(self.btn_import)

        self.btn_generate = QPushButton("🔊 Générer")
        self.btn_generate.setObjectName("btn_primary")
        self.btn_generate.clicked.connect(self._open_generate)
        btn_row1.addWidget(self.btn_generate)
        layout.addLayout(btn_row1)

        btn_row2 = QHBoxLayout()
        self.btn_play = QPushButton("▶ Preview")
        self.btn_play.setObjectName("btn_play")
        self.btn_play.clicked.connect(self._preview)
        btn_row2.addWidget(self.btn_play)

        self.btn_stop = QPushButton("⏹ Stop")
        self.btn_stop.setObjectName("btn_danger")
        self.btn_stop.clicked.connect(lambda: sd.stop())
        btn_row2.addWidget(self.btn_stop)

        self.btn_remove = QPushButton("✕ Retirer")
        self.btn_remove.setObjectName("btn_danger")
        self.btn_remove.clicked.connect(self._remove_selected)
        btn_row2.addWidget(self.btn_remove)
        layout.addLayout(btn_row2)

        self._update_hint()

    def _update_hint(self):
        self.hint_label.setVisible(len(self._files) == 0)

    def _add_files(self, paths: list[str]):
        for path in paths:
            if path not in self._files:
                self._files.append(path)
                item = QListWidgetItem(os.path.basename(path))
                item.setData(Qt.ItemDataRole.UserRole, path)
                item.setToolTip(path)
                self.list_widget.addItem(item)
        self._update_hint()
        self.files_changed.emit(self._files)

    def _import_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Importer des fichiers audio",
            "", "Audio (*.wav *.aif *.aiff *.flac *.ogg);;All files (*)"
        )
        if paths:
            self._add_files(paths)

    def _open_generate(self):
        dlg = GenerateDialog(self.output_dir, self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.generated_path:
            self._add_files([dlg.generated_path])

    def _preview(self):
        item = self.list_widget.currentItem()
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

    def _remove_selected(self):
        for item in self.list_widget.selectedItems():
            path = item.data(Qt.ItemDataRole.UserRole)
            if path in self._files:
                self._files.remove(path)
            row = self.list_widget.row(item)
            self.list_widget.takeItem(row)
        self._update_hint()
        self.files_changed.emit(self._files)

    def get_files(self) -> list[str]:
        return list(self._files)

    def clear_all(self):
        self._files.clear()
        self.list_widget.clear()
        self._update_hint()
        self.files_changed.emit([])
