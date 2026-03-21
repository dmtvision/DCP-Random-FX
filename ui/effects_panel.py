"""
effects_panel.py
Panneau central : ENGINE DES EFFETS
Tabs par famille d'effets + contrôles globaux de randomisation + bouton PROCESS.
"""

from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTabWidget, QScrollArea, QWidget, QSlider, QSpinBox,
    QLineEdit, QSizePolicy, QGroupBox, QProgressBar,
)
from PyQt6.QtCore import Qt, pyqtSignal

from core.effects_registry import EFFECTS, EFFECTS_BY_FAMILY, FAMILIES
from core.randomizer import randomize_all, build_initial_state
from ui.effect_card import EffectCard


class EffectsPanel(QFrame):
    """Panneau central avec tabs par famille + contrôles globaux."""
    process_requested = pyqtSignal()  # demande de traitement
    state_changed = pyqtSignal()       # quand un effet change

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("panel")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # ── Titre ──
        title = QLabel("⚡  EFFECTS ENGINE")
        title.setObjectName("section_title")
        layout.addWidget(title)

        # ── Tabs par famille ──
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.TabPosition.North)
        layout.addWidget(self.tabs, stretch=1)

        # Construction des tabs
        self.cards: list[EffectCard] = []          # toutes les cartes
        self.cards_by_id: dict[str, EffectCard] = {}

        for fam_key, effs in EFFECTS_BY_FAMILY.items():
            fam_info = FAMILIES.get(fam_key, {"label": fam_key, "color": "#555555"})
            tab_widget = self._build_family_tab(effs, fam_info["color"])
            self.tabs.addTab(tab_widget, fam_info["label"])

        # ── Contrôles globaux ──
        self._build_global_controls(layout)

    def _build_family_tab(self, effects: list, accent_color: str) -> QWidget:
        """Construit un onglet pour une famille d'effets."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        vlayout = QVBoxLayout(container)
        vlayout.setContentsMargins(8, 8, 8, 8)
        vlayout.setSpacing(6)

        for eff in effects:
            card = EffectCard(eff, container)
            card.setStyleSheet(f"QFrame#card_active {{ border-left: 3px solid {accent_color}; }}")
            card.state_changed.connect(self.state_changed.emit)
            self.cards.append(card)
            self.cards_by_id[eff["id"]] = card
            vlayout.addWidget(card)

        vlayout.addStretch()
        scroll.setWidget(container)
        return scroll

    def _build_global_controls(self, parent_layout: QVBoxLayout):
        """Contrôles globaux en bas du panneau."""
        group = QGroupBox("RANDOMISATION GLOBALE")
        g_layout = QVBoxLayout(group)
        g_layout.setSpacing(8)

        # Ligne density + count
        sliders_row = QHBoxLayout()

        # Density
        dens_col = QVBoxLayout()
        dens_col.setSpacing(2)
        dens_label = QLabel("Densité")
        dens_label.setStyleSheet("color: #8888aa; font-size: 10px;")
        dens_col.addWidget(dens_label)
        dens_h = QHBoxLayout()
        self.slider_density = QSlider(Qt.Orientation.Horizontal)
        self.slider_density.setRange(0, 100)
        self.slider_density.setValue(50)
        self.lbl_density_val = QLabel("50%")
        self.lbl_density_val.setFixedWidth(36)
        self.lbl_density_val.setStyleSheet("color: #cc99ff; font-weight: bold;")
        self.slider_density.valueChanged.connect(
            lambda v: self.lbl_density_val.setText(f"{v}%")
        )
        dens_h.addWidget(self.slider_density)
        dens_h.addWidget(self.lbl_density_val)
        dens_col.addLayout(dens_h)
        sliders_row.addLayout(dens_col)

        # Count
        cnt_col = QVBoxLayout()
        cnt_col.setSpacing(2)
        cnt_label = QLabel("Nb effets max")
        cnt_label.setStyleSheet("color: #8888aa; font-size: 10px;")
        cnt_col.addWidget(cnt_label)
        cnt_h = QHBoxLayout()
        self.slider_count = QSlider(Qt.Orientation.Horizontal)
        self.slider_count.setRange(1, 12)
        self.slider_count.setValue(5)
        self.lbl_count_val = QLabel("5")
        self.lbl_count_val.setFixedWidth(24)
        self.lbl_count_val.setStyleSheet("color: #cc99ff; font-weight: bold;")
        self.slider_count.valueChanged.connect(
            lambda v: self.lbl_count_val.setText(str(v))
        )
        cnt_h.addWidget(self.slider_count)
        cnt_h.addWidget(self.lbl_count_val)
        cnt_col.addLayout(cnt_h)
        sliders_row.addLayout(cnt_col)

        g_layout.addLayout(sliders_row)

        # Seed row
        seed_row = QHBoxLayout()
        seed_lbl = QLabel("🌱 Seed :")
        seed_lbl.setStyleSheet("color: #8888aa;")
        seed_row.addWidget(seed_lbl)
        self.seed_input = QLineEdit("42")
        self.seed_input.setFixedWidth(50)  # slightly reduced width to prevent overlaps
        self.seed_input.setPlaceholderText("seed")
        seed_row.addWidget(self.seed_input)
        
        from PyQt6.QtWidgets import QCheckBox
        self.chk_rand_per_track = QCheckBox("Rando / piste")
        self.chk_rand_per_track.setToolTip("Génère une chaîne d'effets différente pour chaque fichier du pool")
        self.chk_rand_per_track.setStyleSheet("color: #bbbbcc; font-size: 11px;")
        seed_row.addWidget(self.chk_rand_per_track)

        seed_row.addStretch()

        # Bouton randomize all
        self.btn_rand_all = QPushButton("🎲  RANDOMISER TOUT")
        self.btn_rand_all.setObjectName("btn_primary")
        self.btn_rand_all.clicked.connect(self._do_randomize_all)
        seed_row.addWidget(self.btn_rand_all)
        g_layout.addLayout(seed_row)

        parent_layout.addWidget(group)

        # ── Bouton PROCESS ──
        self.btn_process = QPushButton("▶  PROCESS")
        self.btn_process.setObjectName("btn_process")
        self.btn_process.clicked.connect(self.process_requested.emit)
        parent_layout.addWidget(self.btn_process)

        # ── Barre de progression ──
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)
        parent_layout.addWidget(self.progress_bar)

    def _do_randomize_all(self):
        density = self.slider_density.value() / 100.0
        max_count = self.slider_count.value()
        try:
            seed = int(self.seed_input.text())
        except ValueError:
            import random
            seed = random.randint(0, 99999)
            self.seed_input.setText(str(seed))

        results = randomize_all(EFFECTS, density=density, max_count=max_count, seed=seed)

        for item in results:
            eff_id = item["effect_def"]["id"]
            if eff_id in self.cards_by_id:
                card = self.cards_by_id[eff_id]
                card.set_enabled(item["enabled"])
                card.set_param_values(item["param_values"])

        # Auto-incrémenter seed pour la prochaine rando
        self.seed_input.setText(str(seed + 1))
        self.state_changed.emit()

    def get_randomization_settings(self) -> dict:
        try:
            seed = int(self.seed_input.text())
        except ValueError:
            import random
            seed = random.randint(0, 99999)
        return {
            "density": self.slider_density.value() / 100.0,
            "max_count": self.slider_count.value(),
            "seed": seed,
            "per_track": getattr(self, "chk_rand_per_track", None) is not None and self.chk_rand_per_track.isChecked()
        }

    def get_active_chain(self) -> list[dict]:
        """Retourne la liste des effets activés avec leurs valeurs."""
        return [
            {
                "effect_def": card.effect_def,
                "param_values": card.get_param_values(),
            }
            for card in self.cards
            if card.is_enabled()
        ]

    def set_progress(self, current: int, total: int):
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)
        if current >= total:
            self.progress_bar.setVisible(False)

    def set_processing(self, active: bool):
        self.btn_process.setEnabled(not active)
        self.btn_rand_all.setEnabled(not active)
        if not active:
            self.progress_bar.setVisible(False)
