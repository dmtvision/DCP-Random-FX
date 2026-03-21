# CDP RandomFX (DCP-Random-FX)

A PyQt6-based graphical interface for the **Composers Desktop Project (CDP)**. This tool provides an "Effects Engine" that randomly generates processing chains using various CDP tools, allowing you to batch process audio files with unique, randomized sound design effects.

## Features

- **Input Pool:** Drag & drop your source `.wav` files, or use the built-in sound generator to create basic waveforms (sine, noise, etc.) to process.
- **Effects Engine:** Select which CDP families or specific effects you want to use. You can randomize parameters for a single effect, or use the "Randomize All" feature to build a chaotic processing chain.
- **Per-Track Randomization:** Choose to either apply the exact same effect chain to all input files, or generate a uniquely randomized chain for each file in your pool.
- **Export Pool:** Review your processed files with a built-in playback system, or open the export directory directly.

## Requirements

- Python 3.9+
- The accompanying `requirements.txt` file dependencies.

## Installation

1. Clone or download this repository.
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Make sure you have the [Composers Desktop Project (CDP)](https://www.composersdesktop.com/) binaries available. Upon first launch, the software will ask you to specify the path to your CDP environment/binaries if they are not found.

## Usage

You can easily start the application using the provided script:

**Windows:** Simply double-click on `Start.bat`.

Alternatively, you can run it from the command line:
```bash
python main.py
```

### Workflow

1. **Load Sounds:** Drag and drop audio files into the left panel, or click "Generate" to synthesize a basic tone.
2. **Setup Effects:** In the central engine panel, enable the effects you want to include in the chain. Use the global sliders for Density and Maximum occurrences, and click `🎲 RANDOMISER TOUT` to populate the chain.
3. **Randomize Per Track:** Check the "Rando / piste" box if you want each file to receive a completely different randomized chain based on your density settings.
4. **Process:** Click `PROCESS` at the bottom of the central panel. The logs will display the executed CDP commands.
5. **Listen:** Once complete, your files will appear in the Export Pool on the right. You can click on them for immediate playback.

## License & Credits
GUI created by dmtvision / j-p-higgins.
The underlying audio processing is powered by the [Composers Desktop Project](https://www.composersdesktop.com/).
