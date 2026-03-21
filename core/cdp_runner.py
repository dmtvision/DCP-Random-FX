"""
cdp_runner.py
Moteur d'exécution CDP via subprocess.
Construit les commandes et enchaîne les effets sur des fichiers audio.
"""

import os
import json
import subprocess
import shutil
from pathlib import Path
from datetime import datetime

# Charger la config
_CONFIG_PATH = Path(__file__).parent.parent / "config.json"


def _load_config():
    with open(_CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def find_cdp_binary(name: str) -> str | None:
    """
    Cherche un binaire CDP dans cdp_path de la config, puis dans le PATH système.
    Supporte les dossiers parents (cherche dans _cdprogs, bin, etc.) et les chemins de fichiers.
    """
    cfg = _load_config()
    cdp_path = cfg.get("cdp_path", "").strip()

    if not cdp_path:
        return shutil.which(name)

    # Si l'utilisateur a pointé vers un fichier (ex: soundloomE.exe), on prend le dossier
    if os.path.isfile(cdp_path):
        cdp_path = os.path.dirname(cdp_path)

    # Candidats de dossiers à fouiller
    search_dirs = [
        cdp_path,
        os.path.join(cdp_path, "_cdprogs"),
        os.path.join(cdp_path, "bin"),
        os.path.join(cdp_path, "CDP", "_cdprogs"),
        os.path.join(cdp_path, "_cdp", "_cdprogs"),
    ]

    candidates = [name, name + ".exe"]
    for d in search_dirs:
        if not os.path.isdir(d):
            continue
        for c in candidates:
            full = os.path.join(d, c)
            if os.path.isfile(full):
                return full

    # Fallback : chercher dans PATH système
    return shutil.which(name)


def _ensure_mono(input_file: str, temp_dir: str) -> tuple[str, bool]:
    """
    Si le fichier est stéréo, retourne un fichier mono temporaire en PCM_16.
    Si déjà mono, on le ré-enregistre en PCM_16 par sécurité pour CDP.
    """
    try:
        import soundfile as sf
        data, sr = sf.read(input_file)
        # CDP8 est très sensible au format WAV (préfère PCM_16 ou PCM_24)
        mono_path = os.path.join(temp_dir, f"_tmp_mono_{os.path.basename(input_file)}")
        
        if data.ndim == 2 and data.shape[1] > 1:
            sf.write(mono_path, data[:, 0], sr, subtype='PCM_16')
            return mono_path, True
        else:
            # Même si mono, on s'assure que c'est du PCM_16
            sf.write(mono_path, data, sr, subtype='PCM_16')
            return mono_path, True
    except Exception:
        return input_file, False


def run_effect(
    effect_def: dict,
    param_values: dict,
    input_file: str,
    output_file: str,
    temp_dir: str = "./temp",
) -> tuple[bool, str]:
    """
    Execute a single CDP effect.
    effect_def : entry from effects_registry.EFFECTS
    param_values : dict {param_name: value}
    Returns (success, stderr_or_error_message)
    """
    # Trouver le binaire principal (premier mot de cdp_command)
    cmd_parts = effect_def["cdp_command"].split()
    binary_name = cmd_parts[0]
    mode_args = cmd_parts[1:]

    binary = find_cdp_binary(binary_name)
    if binary is None:
        return False, f"CDP binary '{binary_name}' not found. Check CDP path in config."

    # CDP8 on Windows is very picky: we use absolute paths and backslashes
    binary = os.path.abspath(binary).replace("/", "\\")
    abs_input = os.path.abspath(input_file).replace("/", "\\")
    abs_output = os.path.abspath(output_file).replace("/", "\\")

    # Construire les arguments positionnels dans l'ordre des params
    params = []
    for p in effect_def["params"]:
        val = param_values.get(p["name"], p["default"])
        if p["type"] == "int":
            params.append(str(int(round(float(val)))))
        else:
            # CDP tools on windows sometimes fail with too many decimals
            params.append(f"{float(val):.4f}")

    # Base command
    cmd = [binary] + mode_args + [abs_input, abs_output]

    # Append parameters
    cmd.extend(params)

    os.makedirs(os.path.dirname(output_file) if os.path.dirname(output_file) else temp_dir, exist_ok=True)

    try:
        # Run from the binary's directory to ensure it finds its DLLs and _cdpenv
        binary_dir = os.path.dirname(binary)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=binary_dir,
            timeout=60,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        if result.returncode == 0:
            return True, result.stderr
        else:
            error_msg = result.stdout + "\n" + result.stderr
            return False, error_msg.strip() or f"Return code {result.returncode}"
    except subprocess.TimeoutExpired:
        return False, "CDP process timed out after 60s"
    except Exception as e:
        return False, str(e)


def run_chain(
    active_effects: list[dict],
    input_file: str,
    output_dir: str,
    temp_dir: str = "./temp",
    seed: int = 0,
    progress_callback=None,
) -> tuple[str | None, list[str]]:
    """
    Enchaîne plusieurs effets CDP en série.
    active_effects : liste de dicts {"effect_def": ..., "param_values": ...}
    Retourne (chemin_final_output, liste_de_logs)
    """
    os.makedirs(temp_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    logs = []

    if not active_effects:
        return None, ["No active effects selected."]

    # Convertir en mono si besoin
    current_file, converted = _ensure_mono(input_file, temp_dir)
    if converted:
        logs.append(f"[INFO] Converted stereo → mono: {current_file}")

    total = len(active_effects)

    for i, item in enumerate(active_effects):
        eff = item["effect_def"]
        params = item["param_values"]

        # Fichier temporaire intermédiaire
        if i < total - 1:
            out_file = os.path.join(temp_dir, f"_chain_{i:03d}.wav")
        else:
            # Fichier final
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            base = Path(input_file).stem
            out_file = os.path.join(output_dir, f"{base}_seed{seed}_{ts}.wav")

        logs.append(f"[{i+1}/{total}] Running: {eff['name']} → {out_file}")
        success, stderr_msg = run_effect(eff, params, current_file, out_file, temp_dir)

        if progress_callback:
            progress_callback(i + 1, total)

        if success:
            current_file = out_file
        else:
            logs.append(f"  [ERROR] {eff['name']} failed: {stderr_msg}")
            # Continue avec le fichier précédent plutôt que bloquer
            logs.append(f"  [SKIP] Continuing with previous file.")

    # Nettoyage des fichiers intermédiaires
    for i in range(total - 1):
        tmp = os.path.join(temp_dir, f"_chain_{i:03d}.wav")
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except Exception:
                pass

    if os.path.exists(current_file) and current_file != input_file:
        return current_file, logs
    else:
        return None, logs + ["[ERROR] No output produced."]


def simulate_chain(active_effects: list[dict], input_file: str) -> list[str]:
    """
    Génère la liste des commandes CDP sans les exécuter (dry-run).
    Utile pour le panneau de log.
    """
    lines = []
    for item in active_effects:
        eff = item["effect_def"]
        params = item["param_values"]
        cmd_parts = eff["cdp_command"].split()
        binary = cmd_parts[0]
        mode_args = cmd_parts[1:]
        arg_values = []
        for p in eff["params"]:
            val = params.get(p["name"], p["default"])
            if p["type"] == "int":
                arg_values.append(str(int(round(float(val)))))
            else:
                arg_values.append(f"{float(val):.4f}")
        cmd_str = " ".join([binary] + mode_args + ["<input>", "<output>"] + arg_values)
        lines.append(cmd_str)
    return lines


if __name__ == "__main__":
    print("CDP Runner — test binaire présent :")
    for name in ["gain", "brassage", "stretch", "pitch"]:
        path = find_cdp_binary(name)
        status = path if path else "NOT FOUND"
        print(f"  {name}: {status}")
