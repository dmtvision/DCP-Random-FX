"""
effect_card.py
Widget Qt représentant un seul effet CDP (carte interactive).
Comprend : checkbox active, sliders par paramètre avec valeur, boutons de randomisation.
"""

from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QCheckBox,
    QSlider, QPushButton, QDoubleSpinBox, QSpinBox, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
import random


class ParamRow(QFrame):
    """Une ligne slier+spinbox pour un paramètre."""
    value_changed = pyqtSignal(str, float)  # (param_name, value)

    def __init__(self, param: dict, parent=None):
        super().__init__(parent)
        self.param = param
        self._updating = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(6)

        # Label
        lbl = QLabel(param["name"].replace("_", " "))
        lbl.setFixedWidth(90)
        lbl.setStyleSheet("color: #9999bb; font-size: 11px;")
        lbl.setToolTip(param.get("description", ""))
        layout.addWidget(lbl)

        # Slider
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self._steps = 1000 if param["type"] == "float" else int(param["max"] - param["min"])
        self.slider.setRange(0, self._steps)
        self.slider.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout.addWidget(self.slider)

        # Spinbox
        if param["type"] == "int":
            self.spin = QSpinBox()
            self.spin.setRange(int(param["min"]), int(param["max"]))
            self.spin.setFixedWidth(56)
            self.spin.valueChanged.connect(self._on_spin_changed)
        else:
            self.spin = QDoubleSpinBox()
            self.spin.setRange(param["min"], param["max"])
            self.spin.setDecimals(3)
            self.spin.setSingleStep((param["max"] - param["min"]) / 100)
            self.spin.setFixedWidth(72)
            self.spin.valueChanged.connect(self._on_spin_changed)
        layout.addWidget(self.spin)

        # Bouton randomisation individuelle
        self.btn_rand = QPushButton("🎲")
        self.btn_rand.setObjectName("btn_rand")
        self.btn_rand.setFixedSize(26, 26)
        self.btn_rand.setToolTip(f"Randomiser {param['name']}")
        self.btn_rand.clicked.connect(self.randomize)
        layout.addWidget(self.btn_rand)

        self.slider.valueChanged.connect(self._on_slider_changed)

        # Valeur initiale
        self.set_value(param["default"])

    def _slider_to_value(self, slider_int: int) -> float:
        p = self.param
        ratio = slider_int / self._steps
        val = p["min"] + ratio * (p["max"] - p["min"])
        if p["type"] == "int":
            return int(round(val))
        return round(val, 4)

    def _value_to_slider(self, value: float) -> int:
        p = self.param
        ratio = (value - p["min"]) / max(p["max"] - p["min"], 1e-9)
        return int(ratio * self._steps)

    def _on_slider_changed(self, v: int):
        if self._updating:
            return
        self._updating = True
        val = self._slider_to_value(v)
        self.spin.setValue(val)
        self.value_changed.emit(self.param["name"], float(val))
        self._updating = False

    def _on_spin_changed(self, v):
        if self._updating:
            return
        self._updating = True
        self.slider.setValue(self._value_to_slider(float(v)))
        self.value_changed.emit(self.param["name"], float(v))
        self._updating = False

    def set_value(self, value: float):
        self._updating = True
        self.slider.setValue(self._value_to_slider(value))
        self.spin.setValue(value)
        self._updating = False

    def get_value(self) -> float:
        return float(self.spin.value())

    def randomize(self, rng: random.Random = None):
        if rng is None:
            rng = random.Random()
        p = self.param
        if p["type"] == "int":
            val = rng.randint(int(p["min"]), int(p["max"]))
        else:
            val = round(rng.uniform(p["min"], p["max"]), 4)
        self.set_value(val)


class EffectCard(QFrame):
    """Carte complète pour un effet CDP."""
    state_changed = pyqtSignal()

    def __init__(self, effect_def: dict, parent=None):
        super().__init__(parent)
        self.effect_def = effect_def
        self.setObjectName("card")
        self.setFrameShape(QFrame.Shape.StyledPanel)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        # ── Header ──
        header = QHBoxLayout()
        header.setSpacing(6)

        self.checkbox = QCheckBox(effect_def["name"])
        font = QFont()
        font.setBold(True)
        self.checkbox.setFont(font)
        self.checkbox.stateChanged.connect(self._on_toggle)
        header.addWidget(self.checkbox)

        header.addStretch()

        # Bouton randomise tout l'effet
        btn_rand_all = QPushButton("🎲")
        btn_rand_all.setObjectName("btn_rand")
        btn_rand_all.setFixedSize(26, 26)
        btn_rand_all.setToolTip("Randomiser tous les paramètres")
        btn_rand_all.clicked.connect(self.randomize_all)
        header.addWidget(btn_rand_all)

        layout.addLayout(header)

        # ── Paramètres ──
        self.param_rows: dict[str, ParamRow] = {}
        for p in effect_def["params"]:
            row = ParamRow(p, self)
            row.value_changed.connect(lambda n, v: self.state_changed.emit())
            self.param_rows[p["name"]] = row
            layout.addWidget(row)

        # Si pas de paramètres
        if not effect_def["params"]:
            lbl = QLabel("(Aucun paramètre — effet fixe)")
            lbl.setStyleSheet("color: #555577; font-style: italic; font-size: 10px;")
            layout.addWidget(lbl)

        self._update_style()

    def _on_toggle(self):
        self._update_style()
        self.state_changed.emit()

    def _update_style(self):
        if self.checkbox.isChecked():
            self.setObjectName("card_active")
        else:
            self.setObjectName("card")
        # Force style refresh
        self.style().unpolish(self)
        self.style().polish(self)

    def is_enabled(self) -> bool:
        return self.checkbox.isChecked()

    def set_enabled(self, enabled: bool):
        self.checkbox.setChecked(enabled)

    def get_param_values(self) -> dict:
        return {name: row.get_value() for name, row in self.param_rows.items()}

    def set_param_values(self, values: dict):
        for name, val in values.items():
            if name in self.param_rows:
                self.param_rows[name].set_value(val)

    def get_state(self) -> dict:
        return {
            "effect_def": self.effect_def,
            "enabled": self.is_enabled(),
            "param_values": self.get_param_values(),
        }

    def apply_randomized(self, randomized_dict: dict):
        """Applique un résultat de randomizer.randomize_single_effect()."""
        self.set_param_values(randomized_dict)

    def randomize_all(self):
        rng = random.Random()
        for row in self.param_rows.values():
            row.randomize(rng)
        self.state_changed.emit()
