"""
randomizer.py
Moteur de randomisation pour CDP RandomFX.
3 niveaux : présence des effets, valeurs des paramètres, quantité d'effets actifs.
"""

import random
import copy
from typing import Optional


def randomize_single_effect(effect_def: dict, rng: random.Random = None) -> dict:
    """
    Randomise les valeurs d'un seul effet CDP.
    Retourne un dict {param_name: randomized_value}
    """
    if rng is None:
        rng = random.Random()
    result = {}
    for p in effect_def["params"]:
        if p["type"] == "int":
            result[p["name"]] = rng.randint(int(p["min"]), int(p["max"]))
        else:
            result[p["name"]] = round(rng.uniform(p["min"], p["max"]), 4)
    return result


def randomize_all(
    effects_registry: list[dict],
    density: float = 0.5,
    max_count: int = 6,
    seed: Optional[int] = None,
) -> list[dict]:
    """
    Randomise l'ensemble des effets.
    density    : probabilité (0–1) qu'un effet soit activé
    max_count  : nombre max d'effets actifs simultanément
    seed       : graine pour reproductibilité

    Retourne une liste de dicts :
    [
      {
        "effect_def": <effect>,
        "enabled": True/False,
        "param_values": {param_name: value},
      },
      ...
    ]
    """
    rng = random.Random(seed)

    # Mélanger l'ordre des effets
    shuffled = list(effects_registry)
    rng.shuffle(shuffled)

    results = []
    active_count = 0

    for eff in shuffled:
        # Décider si l'effet est présent
        enabled = (rng.random() < density) and (active_count < max_count)
        if enabled:
            active_count += 1

        param_vals = randomize_single_effect(eff, rng)

        results.append({
            "effect_def": eff,
            "enabled": enabled,
            "param_values": param_vals,
        })

    # Trier par famille pour un affichage cohérent
    family_order = ["granular", "pitch", "spectral", "time", "distortion", "amplitude", "filter", "texture"]
    results.sort(key=lambda x: family_order.index(x["effect_def"]["family"])
                 if x["effect_def"]["family"] in family_order else 99)

    return results


def get_active_chain(randomized_results: list[dict]) -> list[dict]:
    """
    Filtre et retourne seulement les effets activés,
    dans l'ordre pour run_chain().
    """
    return [
        {
            "effect_def": item["effect_def"],
            "param_values": item["param_values"],
        }
        for item in randomized_results
        if item["enabled"]
    ]


def build_initial_state(effects_registry: list[dict]) -> list[dict]:
    """
    Crée l'état initial (tous désactivés, valeurs par défaut).
    Utilisé pour initialiser l'UI au démarrage.
    """
    results = []
    for eff in effects_registry:
        param_vals = {p["name"]: p["default"] for p in eff["params"]}
        results.append({
            "effect_def": eff,
            "enabled": False,
            "param_values": param_vals,
        })
    return results


def state_from_ui(ui_cards: list) -> list[dict]:
    """
    Lit l'état actuel de chaque EffectCard Qt et retourne
    une liste compatible avec get_active_chain().
    ui_cards : liste d'instances EffectCard avec méthodes get_state().
    """
    return [card.get_state() for card in ui_cards]


if __name__ == "__main__":
    from core.effects_registry import EFFECTS

    print("=== Test randomizer ===")
    # Test déterministe
    r1 = randomize_all(EFFECTS, density=0.5, max_count=6, seed=42)
    r2 = randomize_all(EFFECTS, density=0.5, max_count=6, seed=42)
    assert r1 == r2, "❌ Non-déterministe avec la même seed !"
    print(f"✅ Déterministe avec seed=42")

    active = get_active_chain(r1)
    print(f"   {len(active)} effets actifs :")
    for item in active:
        eff = item["effect_def"]
        print(f"     [{eff['family']}] {eff['name']} → {item['param_values']}")

    # Test seed différente
    r3 = randomize_all(EFFECTS, seed=99)
    assert r3 != r1, "❌ Seeds différentes donnent le même résultat !"
    print("✅ Seeds différentes → résultats différents")
