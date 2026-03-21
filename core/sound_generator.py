"""
sound_generator.py
Génère des sons source sans import audio externe.
Utilise numpy + soundfile pour synthèse pure Python.
"""

import os
import numpy as np
import soundfile as sf
from pathlib import Path
from datetime import datetime

SAMPLERATE = 44100


def _save(data: np.ndarray, sr: int, output_dir: str, name_hint: str) -> str:
    """Normalise et sauvegarde un array numpy en WAV. Retourne le chemin."""
    os.makedirs(output_dir, exist_ok=True)
    # Normalisation en -1..1 avec petite marge
    peak = np.max(np.abs(data))
    if peak > 0:
        data = data / peak * 0.9
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    path = os.path.join(output_dir, f"gen_{name_hint}_{ts}.wav")
    # Save to wav (CDP prefers PCM_16 for stability)
    sf.write(path, data, sr, subtype='PCM_16')
    return path


# ─────────────────────────────────────────────────
# Générators
# ─────────────────────────────────────────────────

def gen_sine(duration: float, sr: int = SAMPLERATE, freq: float = 440.0, **kwargs) -> np.ndarray:
    """Sinusoïde pure."""
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    return np.sin(2 * np.pi * freq * t)


def gen_sawtooth(duration: float, sr: int = SAMPLERATE, freq: float = 220.0, **kwargs) -> np.ndarray:
    """Dent de scie (somme d'harmoniques)."""
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    wave = np.zeros_like(t)
    max_harm = int(sr / (2 * freq))
    for k in range(1, min(max_harm, 40) + 1):
        wave += ((-1) ** (k + 1)) / k * np.sin(2 * np.pi * k * freq * t)
    return wave * (2 / np.pi)


def gen_white_noise(duration: float, sr: int = SAMPLERATE, **kwargs) -> np.ndarray:
    """Bruit blanc."""
    n = int(sr * duration)
    return np.random.uniform(-1.0, 1.0, n)


def gen_pink_noise(duration: float, sr: int = SAMPLERATE, **kwargs) -> np.ndarray:
    """Bruit rose (approximation Voss-McCartney)."""
    n = int(sr * duration)
    n_rows = 16
    array = np.full((n_rows, n), np.nan)
    array[0, :] = np.random.random(n)
    array[:, 0] = np.random.random(n_rows)
    cols = np.random.geometric(0.5, n)
    cols = np.clip(cols, 0, n_rows - 1)
    for col in range(n):
        array[cols[col], col] = np.random.random()
    # Forward fill
    mask = np.isnan(array)
    idx = np.where(~mask, np.arange(n), 0)
    np.maximum.accumulate(idx, axis=1, out=idx)
    out = array[np.arange(n_rows)[:, None], idx]
    pink = out.sum(axis=0)
    pink -= pink.mean()
    return pink


def gen_pulse_train(duration: float, sr: int = SAMPLERATE, freq: float = 100.0, **kwargs) -> np.ndarray:
    """Série d'impulsions régulières."""
    n = int(sr * duration)
    period = int(sr / freq)
    wave = np.zeros(n)
    wave[::period] = 1.0
    # Adoucir chaque impulsion avec env courte
    env_len = min(int(sr * 0.002), period // 2)
    env = np.exp(-np.linspace(0, 8, env_len))
    for idx in range(0, n, period):
        end = min(idx + env_len, n)
        wave[idx:end] *= env[:end - idx]
    return wave


def gen_glitch_burst(duration: float, sr: int = SAMPLERATE, density: float = 0.3, **kwargs) -> np.ndarray:
    """Rafales de bruit blanc courtes sur fond de silence."""
    n = int(sr * duration)
    wave = np.zeros(n)
    burst_len = int(sr * 0.02)  # 20ms burst
    n_bursts = int(density * (duration / 0.02))
    for _ in range(n_bursts):
        start = np.random.randint(0, max(1, n - burst_len))
        wave[start:start + burst_len] = np.random.uniform(-1, 1, burst_len)
    return wave


def gen_sine_sweep(
    duration: float, sr: int = SAMPLERATE,
    freq_start: float = 50.0, freq_end: float = 8000.0, **kwargs
) -> np.ndarray:
    """Sweep sinusoïdal (exponentiel par défaut)."""
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    # Fréquence instantanée géométrique
    k = (freq_end / freq_start) ** (1 / duration)
    phase = 2 * np.pi * freq_start * (k ** t - 1) / np.log(k)
    return np.sin(phase)


# ─────────────────────────────────────────────────
# Dispatching principal
# ─────────────────────────────────────────────────

GENERATORS = {
    "sine":        gen_sine,
    "sawtooth":    gen_sawtooth,
    "white_noise": gen_white_noise,
    "pink_noise":  gen_pink_noise,
    "pulse_train": gen_pulse_train,
    "glitch_burst":gen_glitch_burst,
    "sine_sweep":  gen_sine_sweep,
}

GENERATOR_LABELS = {
    "sine":        "Sinusoïde",
    "sawtooth":    "Dent de scie",
    "white_noise": "Bruit blanc",
    "pink_noise":  "Bruit rose",
    "pulse_train": "Train d'impulsions",
    "glitch_burst":"Glitch / Rafales",
    "sine_sweep":  "Sweep sinusoïdal",
}

# Paramètres exposables par type dans l'UI
GENERATOR_PARAMS = {
    "sine":         [{"name": "freq",       "label": "Fréquence (Hz)",  "min": 20,    "max": 8000,  "default": 440}],
    "sawtooth":     [{"name": "freq",       "label": "Fréquence (Hz)",  "min": 20,    "max": 2000,  "default": 220}],
    "white_noise":  [],
    "pink_noise":   [],
    "pulse_train":  [{"name": "freq",       "label": "Fréquence (Hz)",  "min": 1,     "max": 500,   "default": 100}],
    "glitch_burst": [{"name": "density",    "label": "Densité (0–1)",   "min": 0.01,  "max": 1.0,   "default": 0.3}],
    "sine_sweep":   [
        {"name": "freq_start", "label": "Fréq. départ (Hz)", "min": 20,   "max": 2000,  "default": 50},
        {"name": "freq_end",   "label": "Fréq. arrivée (Hz)","min": 200,  "max": 20000, "default": 8000},
    ],
}


def generate_sound(
    type_name: str,
    duration: float,
    output_dir: str,
    sr: int = SAMPLERATE,
    **kwargs,
) -> str:
    """
    Génère un son et le sauvegarde.
    type_name : clé dans GENERATORS
    Retourne le chemin du fichier WAV créé.
    """
    if type_name not in GENERATORS:
        raise ValueError(f"Unknown generator: {type_name}. Available: {list(GENERATORS.keys())}")

    gen_fn = GENERATORS[type_name]
    data = gen_fn(duration=duration, sr=sr, **kwargs)
    path = _save(data, sr, output_dir, type_name)
    return path


if __name__ == "__main__":
    import tempfile
    out = tempfile.mkdtemp()
    print("Test génération de sons :")
    for name in GENERATORS:
        path = generate_sound(name, 2.0, out)
        data, sr = sf.read(path)
        print(f"  [{name}] OK → {path}  shape={data.shape}  sr={sr}")
