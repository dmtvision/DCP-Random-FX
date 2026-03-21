"""
effects_registry.py
Catalogue complet des effets CDP organisés par famille.
Chaque effet définit : id, nom, commande CDP, famille, et paramètres numériques.

IMPORTANT: Every cdp_command has been verified against the actual CDP Release 8 
binaries in _cdprogs/ using their --help output. The first word is the binary name,
followed by subcommand and mode number, then positional params follow in/out files.
"""

FAMILIES = {
    "granular":   {"label": "🌀 Granular",    "color": "#7c5cbf"},
    "pitch":      {"label": "🎚️ Pitch",        "color": "#5c8bbf"},
    "spectral":   {"label": "📻 Spectral",     "color": "#2e8b6e"},
    "time":       {"label": "⏱️ Time",          "color": "#b07d28"},
    "distortion": {"label": "🌊 Distortion",   "color": "#b03a2e"},
    "amplitude":  {"label": "🔊 Amplitude",    "color": "#2874a6"},
    "filter":     {"label": "🎛️ Filter",        "color": "#1a7a4a"},
    "texture":    {"label": "🔁 Texture",      "color": "#8e44ad"},
}


def _param(name, min_v, max_v, default, ptype="float", description=""):
    return {
        "name": name,
        "min": min_v,
        "max": max_v,
        "default": default,
        "type": ptype,
        "description": description,
    }


EFFECTS = [
    # ─────────────────────── GRANULAR ───────────────────────
    # modify brassage 5 infile outfile velocity density hvelocity hrdensity pitch ...
    # mode 5 = "granulate" : velocity density hvelocity hrdensity pitch amp space brange
    {
        "id": "brassage_gran",
        "name": "Granulate",
        "cdp_command": "modify brassage 5",
        "family": "granular",
        "params": [
            _param("velocity",  0.5, 4.0, 1.0, description="Grain speed (ratio)"),
            _param("density",   0.5, 8.0, 2.0, description="Density of grains"),
        ],
    },
    # modify brassage 6 infile outfile velocity density hvelocity hrdensity pitch amp space brange
    # mode 6 = "brassage" (full): same args as 5 but more random
    {
        "id": "brassage_full",
        "name": "Brassage",
        "cdp_command": "modify brassage 6",
        "family": "granular",
        "params": [
            _param("velocity",  0.5, 4.0, 1.0, description="Grain speed (ratio)"),
            _param("density",   0.5, 8.0, 2.0, description="Density of grains"),
        ],
    },
    # grain timewarp infile outfile timestretch-ratio
    {
        "id": "grain_timewarp",
        "name": "Grain Time Warp",
        "cdp_command": "grain timewarp",
        "family": "granular",
        "params": [
            _param("stretch", 0.25, 4.0, 1.0,  description="Time stretch ratio (2=double intergrain)"),
        ],
    },


    # ─────────────────────── PITCH ───────────────────────
    # modify speed 1 infile outfile speed
    {
        "id": "speed",
        "name": "Speed / Pitch",
        "cdp_command": "modify speed 1",
        "family": "pitch",
        "params": [
            _param("speed", 0.25, 4.0, 1.0, description="Speed ratio (2=octave up, 0.5=octave down)"),
        ],
    },
    # modify speed 2 infile outfile semitone-transpos
    {
        "id": "transp_semi",
        "name": "Transpose (Semitones)",
        "cdp_command": "modify speed 2",
        "family": "pitch",
        "params": [
            _param("semitones", -24.0, 24.0, 0.0, description="Semitone transposition"),
        ],
    },
    # modify speed 6 infile outfile vibrate vibdepth
    {
        "id": "vibrato",
        "name": "Vibrato",
        "cdp_command": "modify speed 6",
        "family": "pitch",
        "params": [
            _param("vibrate",  0.5,  12.0, 5.0, description="Vibrato rate (Hz)"),
            _param("vibdepth", 0.1,  2.0,  0.5, description="Vibrato depth (semitones)"),
        ],
    },
    # distort pitch infile outfile octvary
    {
        "id": "distort_pitch",
        "name": "Pitch Warp",
        "cdp_command": "distort pitch",
        "family": "pitch",
        "params": [
            _param("octvary", 0.1, 4.0, 0.5, description="Max pitch variation (octaves)"),
        ],
    },

    # ─────────────────────── SPECTRAL ───────────────────────
    # NOTE: blur blur, blur scatter, extend freeze, pitch transp
    # all need spectral (.ana) input, not WAV. Removed from registry.


    # ─────────────────────── TIME ───────────────────────
    # stretch time 1 infile outfile timestretch
    {
        "id": "stretch_time",
        "name": "Time Stretch",
        "cdp_command": "stretch time 1",
        "family": "time",
        "params": [
            _param("timestretch", 0.5, 8.0, 2.0, description="Time stretch ratio"),
        ],
    },
    # reverb infile outfile rgain mix rvbtime absorb lpfreq trailertime
    {
        "id": "reverb",
        "name": "Reverb",
        "cdp_command": "reverb",
        "family": "time",
        "params": [
            _param("rgain",       0.0,  1.0, 0.5, description="Reverb level (0-1)"),
            _param("mix",         0.0,  1.0, 0.5, description="Dry/wet mix (1=dry, 0=wet)"),
            _param("rvbtime",     0.1, 10.0, 2.0, description="Reverb time (s)"),
            _param("absorb",      0.0,  1.0, 0.3, description="HF damping (0-1)"),
            _param("lpfreq",      500, 16000, 8000, description="LP filter freq (Hz)"),
            _param("trailertime", 0.1,  5.0, 1.0, description="Trailer duration (s)"),
        ],
    },
    # sfecho echo infile outfile delay attenuation totaldur
    # NOTE: delay range is 1.0 to 3600.0 (not ms, but file-relative)
    {
        "id": "echo",
        "name": "Echo",
        "cdp_command": "sfecho echo",
        "family": "time",
        "params": [
            _param("delay",       1.0, 60.0, 2.0,  description="Delay time (file-relative)"),
            _param("attenuation", 0.1,  0.9, 0.5,  description="Echo decay (0-1)"),
            _param("totaldur",    2.0, 30.0, 10.0, description="Max output duration (s)"),
        ],
    },

    # ─────────────────────── DISTORTION ───────────────────────
    # distort repeat infile outfile multiplier
    {
        "id": "distort_repeat",
        "name": "Waveset Repeat",
        "cdp_command": "distort repeat",
        "family": "distortion",
        "params": [
            _param("multiplier", 2, 20, 4, ptype="int", description="Wavecycle repeat count"),
        ],
    },
    # distort overload 1 infile outfile clip_level depth
    {
        "id": "distort_overload",
        "name": "Overload",
        "cdp_command": "distort overload 1",
        "family": "distortion",
        "params": [
            _param("clip_level", 0.1, 1.0, 0.5, description="Clip level (0-1)"),
            _param("depth",      0.0, 1.0, 0.5, description="Distortion depth (0-1)"),
        ],
    },
    # distort reform 1-7 infile outfile  (no extra params for modes 1-7)
    {
        "id": "distort_reform",
        "name": "Waveshape Reform",
        "cdp_command": "distort reform 1",
        "family": "distortion",
        "params": [],
    },

    # ─────────────────────── AMPLITUDE ───────────────────────
    # envel warp 1 sndfile outsndfile wsize (mode 1 = normalise)
    {
        "id": "normalise",
        "name": "Normalise",
        "cdp_command": "envel warp 1",
        "family": "amplitude",
        "params": [
            _param("wsize", 5, 100, 50, ptype="int", description="Envelope window (ms)"),
        ],
    },
    # envel warp 4 sndfile outsndfile wsize attenuation
    {
        "id": "attenuate",
        "name": "Attenuate",
        "cdp_command": "envel warp 4",
        "family": "amplitude",
        "params": [
            _param("wsize",       5,   100, 50,  ptype="int", description="Envelope window (ms)"),
            _param("attenuation", 0.0, 1.0, 0.5, description="Attenuation amount (0-1)"),
        ],
    },
    # envel tremolo 1 infile outfile frq depth gain
    {
        "id": "tremolo",
        "name": "Tremolo",
        "cdp_command": "envel tremolo 1",
        "family": "amplitude",
        "params": [
            _param("frq",   0.5, 50.0, 5.0,  description="Tremolo frequency (Hz)"),
            _param("depth", 0.0, 1.0,  0.25, description="Tremolo depth (0-1)"),
            _param("gain",  0.1, 1.0,  1.0,  description="Output gain (0-1)"),
        ],
    },

    # ─────────────────────── FILTER ───────────────────────
    # filter lohi 1 infile outfile attenuation pass-band stop-band
    # If stop > pass => lowpass ; if stop < pass => highpass
    {
        "id": "filter_lowpass",
        "name": "Low Pass",
        "cdp_command": "filter lohi 1",
        "family": "filter",
        "params": [
            _param("attenuation", -96, -6,   -48,  ptype="int", description="Attenuation (dB)"),
            _param("passband",    200, 8000, 4000,  description="Pass-band freq (Hz)"),
            _param("stopband",    500, 16000, 6000, description="Stop-band freq (Hz, > pass)"),
        ],
    },
    # filter lohi 1 but with stop < pass => highpass
    {
        "id": "filter_highpass",
        "name": "High Pass",
        "cdp_command": "filter lohi 1",
        "family": "filter",
        "params": [
            _param("attenuation", -96, -6,   -48,  ptype="int", description="Attenuation (dB)"),
            _param("passband",    500, 16000, 2000, description="Pass-band freq (Hz)"),
            _param("stopband",    20,  8000,  500,  description="Stop-band freq (Hz, < pass)"),
        ],
    },
    # filter variable 2 infile outfile acuity gain frq  (mode 2 = bandpass)
    {
        "id": "filter_bandpass",
        "name": "Band Pass",
        "cdp_command": "filter variable 2",
        "family": "filter",
        "params": [
            _param("acuity", 0.001, 1.0,  0.1,    description="Filter acuity (tighter=smaller)"),
            _param("gain",   0.1,   10.0, 1.0,    description="Output gain"),
            _param("frq",    100,   8000, 1000,    description="Center frequency (Hz)"),
        ],
    },
    # filter sweeping 2 infile outfile acuity gain lofrq hifrq sweepfrq (mode 2 = bandpass sweep)
    {
        "id": "filter_sweep",
        "name": "Filter Sweep",
        "cdp_command": "filter sweeping 2",
        "family": "filter",
        "params": [
            _param("acuity",   0.001, 1.0,   0.05,  description="Filter acuity"),
            _param("gain",     0.1,   10.0,  1.0,   description="Output gain"),
            _param("lofrq",    50,    2000,  200,    description="Low frequency limit (Hz)"),
            _param("hifrq",    1000,  16000, 4000,   description="High frequency limit (Hz)"),
            _param("sweepfrq", 0.1,   20.0,  2.0,   description="Sweep frequency (Hz)"),
        ],
    },

    # ─────────────────────── TEXTURE ───────────────────────
    # scramble scramble 1 infile outfile dur seed
    {
        "id": "scramble",
        "name": "Scramble",
        "cdp_command": "scramble scramble 1",
        "family": "texture",
        "params": [
            _param("dur",  1.0, 30.0, 5.0,    description="Output duration (s)"),
            _param("seed", 0,   256,  42,      ptype="int", description="Random seed (0-256)"),
        ],
    },
    # tremolo tremolo 1 infile outfile frq depth gain fineness
    {
        "id": "tremolo_texture",
        "name": "Tremolo Texture",
        "cdp_command": "tremolo tremolo 1",
        "family": "texture",
        "params": [
            _param("frq",      0.5,  50.0, 8.0,  description="Tremolo freq (Hz)"),
            _param("depth",    0.0,  1.0,  0.8,  description="Tremolo depth (0-1)"),
            _param("gain",     0.1,  1.0,  1.0,  description="Output gain (0-1)"),
            _param("fineness", 1,    10,   2,    ptype="int", description="Fineness (squeeze width)"),
        ],
    },
]

# Index par id pour accès rapide
EFFECTS_BY_ID = {e["id"]: e for e in EFFECTS}

# Index par famille
EFFECTS_BY_FAMILY = {}
for eff in EFFECTS:
    fam = eff["family"]
    EFFECTS_BY_FAMILY.setdefault(fam, []).append(eff)


if __name__ == "__main__":
    print(f"Total effets CDP : {len(EFFECTS)}")
    for fam, effs in EFFECTS_BY_FAMILY.items():
        print(f"  [{fam}] {len(effs)} effets : {[e['name'] for e in effs]}")
