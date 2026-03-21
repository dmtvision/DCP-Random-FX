"""
main_window.py
Fenêtre principale de CDP RandomFX.
Layout 3 colonnes : INPUT POOL | EFFECTS ENGINE | EXPORT POOL
+ header, log panel, menu.
"""

import os
import json
import threading
from pathlib import Path
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QSplitter, QFrame, QTextEdit, QPushButton, QMessageBox,
    QFileDialog, QMenu, QMenuBar, QInputDialog, QStatusBar,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QObject
from PyQt6.QtGui import QFont, QAction

from ui.pool_panel import PoolPanel
from ui.effects_panel import EffectsPanel
from ui.export_panel import ExportPanel
from core.cdp_runner import run_chain, simulate_chain


class ProcessWorker(QObject):
    """Thread worker pour le traitement CDP (non-bloquant)."""
    progress = pyqtSignal(int, int)
    log_line = pyqtSignal(str)
    file_done = pyqtSignal(str)
    finished = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(self, files, active_chain, output_dir, temp_dir, rand_settings):
        super().__init__()
        self.files = files
        self.base_chain = active_chain
        self.output_dir = output_dir
        self.temp_dir = temp_dir
        self.rand_settings = rand_settings
        self._running = True

    def run(self):
        from core.randomizer import randomize_all, get_active_chain
        from core.effects_registry import EFFECTS

        total_files = len(self.files)
        for fi, input_file in enumerate(self.files):
            if not self._running:
                break
            self.log_line.emit(f"\n─── Fichier {fi+1}/{total_files}: {Path(input_file).name} ───")

            if self.rand_settings.get("per_track"):
                track_seed = self.rand_settings["seed"] + fi
                all_effs = randomize_all(
                    EFFECTS,
                    density=self.rand_settings["density"],
                    max_count=self.rand_settings["max_count"],
                    seed=track_seed,
                )
                current_chain = get_active_chain(all_effs)
            else:
                current_chain = self.base_chain

            total_effects = len(current_chain)

            def prog_cb(cur, tot):
                # progress over all files
                global_cur = fi * tot + cur
                global_tot = total_files * tot
                self.progress.emit(global_cur, global_tot)

            output, logs = run_chain(
                current_chain,
                input_file,
                self.output_dir,
                temp_dir=self.temp_dir,
                seed=self.rand_settings["seed"] + fi,
                progress_callback=prog_cb,
            )

            for line in logs:
                self.log_line.emit(line)

            if output and os.path.exists(output):
                self.file_done.emit(output)

        self.finished.emit()

    def stop(self):
        self._running = False


class MainWindow(QMainWindow):

    def __init__(self, config: dict):
        super().__init__()
        self.config = config
        self._worker = None
        self._thread = None

        self.setWindowTitle("CDP RandomFX")
        self.setMinimumSize(1200, 720)
        self.resize(1400, 820)

        self._build_menu()
        self._build_ui()
        self._check_cdp()

    def _build_menu(self):
        menu = self.menuBar()

        # Fichier
        file_menu = menu.addMenu("&Fichier")
        act_cdp = QAction("🔧 Configurer CDP path…", self)
        act_cdp.triggered.connect(self._config_cdp)
        file_menu.addAction(act_cdp)

        file_menu.addSeparator()
        act_save = QAction("💾 Sauvegarder preset…", self)
        act_save.triggered.connect(self._save_preset)
        file_menu.addAction(act_save)

        act_load = QAction("📂 Charger preset…", self)
        act_load.triggered.connect(self._load_preset)
        file_menu.addAction(act_load)

        file_menu.addSeparator()
        act_quit = QAction("Quitter", self)
        act_quit.triggered.connect(self.close)
        file_menu.addAction(act_quit)

        # Aide
        help_menu = menu.addMenu("&Aide")
        act_about = QAction("À propos de CDP", self)
        act_about.triggered.connect(lambda: QMessageBox.information(
            self, "CDP", "Composers Desktop Project\nhttps://www.composersdesktop.com/\n\nSoundThread GUI by j-p-higgins"
        ))
        help_menu.addAction(act_about)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_v = QVBoxLayout(central)
        main_v.setContentsMargins(12, 8, 12, 8)
        main_v.setSpacing(8)

        # ── Header ──
        header = self._build_header()
        main_v.addWidget(header)

        # ── 3 colonnes ──
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        output_dir = self.config.get("output_dir", "./exports")
        temp_dir   = self.config.get("temp_dir", "./temp")
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(temp_dir, exist_ok=True)

        self.pool_panel   = PoolPanel(output_dir)
        self.effects_panel = EffectsPanel()
        self.export_panel  = ExportPanel(output_dir)

        splitter.addWidget(self.pool_panel)
        splitter.addWidget(self.effects_panel)
        splitter.addWidget(self.export_panel)
        splitter.setSizes([280, 700, 320])

        main_v.addWidget(splitter, stretch=1)

        # ── Log panel (collapsable) ──
        self.log_frame, self.log_text, self.btn_log_toggle = self._build_log_panel()
        main_v.addWidget(self.log_frame)

        # ── Status bar ──
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Prêt. Chargez ou générez des sons, sélectionnez des effets, puis PROCESS.")

        # ── Connexions ──
        self.effects_panel.process_requested.connect(self._do_process)

    def _build_header(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet("QFrame { background: transparent; }")
        h = QHBoxLayout(frame)
        h.setContentsMargins(0, 0, 0, 0)

        # Logo / titre
        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        t1 = QLabel("⚡ CDP RANDOMFX")
        t1.setObjectName("header_title")
        t2 = QLabel("COMPOSERS DESKTOP PROJECT • EFFECT RANDOMIZER")
        t2.setObjectName("header_sub")
        title_col.addWidget(t1)
        title_col.addWidget(t2)
        h.addLayout(title_col)
        h.addStretch()

        # Indicateur CDP
        self.lbl_cdp_status = QLabel("CDP : ⚫ non vérifié")
        self.lbl_cdp_status.setStyleSheet("color: #555577; font-size: 11px;")
        h.addWidget(self.lbl_cdp_status)

        return frame

    def _build_log_panel(self):
        frame = QFrame()
        frame.setObjectName("panel")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(4)

        header = QHBoxLayout()
        lbl = QLabel("📋 LOG DES COMMANDES")
        lbl.setObjectName("section_title")
        header.addWidget(lbl)
        header.addStretch()

        btn = QPushButton("▼ Masquer")
        btn.setObjectName("btn_icon")
        btn.setCheckable(True)
        header.addWidget(btn)
        layout.addLayout(header)

        log_text = QTextEdit()
        log_text.setReadOnly(True)
        log_text.setMaximumHeight(120)
        log_text.setPlaceholderText("Les commandes CDP exécutées apparaîtront ici…")
        layout.addWidget(log_text)

        def toggle_log(checked):
            log_text.setVisible(not checked)
            btn.setText("▶ Afficher" if checked else "▼ Masquer")

        btn.toggled.connect(toggle_log)
        return frame, log_text, btn

    def _check_cdp(self):
        from core.cdp_runner import find_cdp_binary
        # We check for 'modify', which is a main parent binary in CDP8.
        # Older versions might have 'gain' directly, so we check both.
        binary = find_cdp_binary("modify") or find_cdp_binary("gain")
        if binary:
            self.lbl_cdp_status.setText("CDP : ✅ OK")
            self.lbl_cdp_status.setStyleSheet("color: #44bb77; font-size: 11px;")
        else:
            self.lbl_cdp_status.setText("CDP : ❌ Non trouvé")
            self.lbl_cdp_status.setStyleSheet("color: #cc4444; font-size: 11px;")

    def _do_process(self):
        files = self.pool_panel.get_files()
        if not files:
            QMessageBox.warning(self, "Aucun fichier", "Ajoutez des fichiers dans le pool d'entrée.")
            return

        active_chain = self.effects_panel.get_active_chain()
        rand_settings = getattr(self.effects_panel, "get_randomization_settings", lambda: {"per_track": False, "seed": 0})()

        if not active_chain and not rand_settings.get("per_track"):
            QMessageBox.warning(self, "Aucun effet", "Activez au moins un effet dans l'Effects Engine ou cochez 'Rando / piste'.")
            return

        if rand_settings.get("per_track"):
            from core.randomizer import randomize_all, get_active_chain
            from core.effects_registry import EFFECTS
            all_effs = randomize_all(
                EFFECTS,
                density=rand_settings["density"],
                max_count=rand_settings["max_count"],
                seed=rand_settings["seed"]
            )
            sim_chain = get_active_chain(all_effs)
        else:
            sim_chain = active_chain

        # Dry run log
        self.log_text.append("\n=== DRY RUN ===")
        for cmd in simulate_chain(sim_chain, files[0]):
            self.log_text.append(f"  $ {cmd}")

        output_dir = self.config.get("output_dir", "./exports")
        temp_dir   = self.config.get("temp_dir", "./temp")

        self.effects_panel.set_processing(True)
        self.status.showMessage("Traitement en cours…")

        # Thread non-bloquant
        self._thread = QThread()
        self._worker = ProcessWorker(files, active_chain, output_dir, temp_dir, rand_settings)
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self.effects_panel.set_progress)
        self._worker.log_line.connect(self.log_text.append)
        self._worker.file_done.connect(self.export_panel.add_file)
        self._worker.finished.connect(self._on_process_done)
        self._worker.finished.connect(self._thread.quit)

        self._thread.start()

    def _on_process_done(self):
        self.effects_panel.set_processing(False)
        self.status.showMessage("Traitement terminé ✅")

    # ── Preset ──────────────────────────────────────────────────────────

    def _save_preset(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Sauvegarder preset", "", "CDP Preset (*.cdprfx);;JSON (*.json)"
        )
        if not path:
            return
        state = {}
        for card in self.effects_panel.cards:
            s = card.get_state()
            state[s["effect_def"]["id"]] = {
                "enabled": s["enabled"],
                "params": s["param_values"],
            }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
        self.status.showMessage(f"Preset sauvegardé : {path}")

    def _load_preset(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Charger preset", "", "CDP Preset (*.cdprfx);;JSON (*.json)"
        )
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                state = json.load(f)
            for card in self.effects_panel.cards:
                eff_id = card.effect_def["id"]
                if eff_id in state:
                    card.set_enabled(state[eff_id].get("enabled", False))
                    card.set_param_values(state[eff_id].get("params", {}))
            self.status.showMessage(f"Preset chargé : {path}")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de charger le preset :\n{e}")

    # ── Config ──────────────────────────────────────────────────────────

    def _config_cdp(self):
        current = self.config.get("cdp_path", "")
        folder = QFileDialog.getExistingDirectory(
            self, "Dossier bin/ de CDP", current
        )
        if folder:
            self.config["cdp_path"] = folder
            # Sauvegarder dans config.json
            cfg_path = Path(__file__).parent.parent / "config.json"
            with open(cfg_path, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=2)
            self._check_cdp()
            self.status.showMessage(f"CDP path mis à jour : {folder}")
