# Forge

> Forge is an intelligent asset optimization tool for Ren'Py projects.
> Reduce project size while preserving references, protecting your original files, and validating the optimized result before you trust it.
>
> *Created by Strashii*

```text
Original Project     3.28 GB
Optimized Project    1.34 GB
Space Saved          59.17%
Assets Optimized     1,558
Integrity            PASS
```

## Features

- **Safe Workspace Staging**: Forge works entirely on a temporary copy of your game. Your original files are never touched or modified.
- **Reference Intelligence**: Reads and parses your `.rpy` scripts to understand exactly how images and audio files are referenced. If an asset is resolved dynamically or via string concatenation, Forge protects it to prevent breaking the game.
- **Adaptive Optimization**: Automatically selects the best safe compression method (converting PNG to WebP, optimizing lossy/lossless PNG, or downmixing and compressing OGG/MP3 audio) based on the asset type and its usage.
- **Integrity Validation**: Runs a full structure and reference validation check after optimization. If anything looks off or could fail at runtime, the optimization is rejected immediately.
- **Desktop Integration**: Includes a simple integration script for KDE Plasma. Once registered, you can right-click any project folder in Dolphin and select "Forge — Optimize Game".
- **Single Instance Enforcement**: Runs a local daemon to handle arguments cleanly. If you trigger an optimization while Forge is already running, the path is sent to the existing window instead of launching a redundant process.

## Installation

Forge is packaged as a standalone Linux AppImage. No Python environment or pip setup is required.

1. Grab the latest `Forge-x86_64.AppImage` from the Releases section.
2. Make it executable:
   ```bash
   chmod +x Forge-x86_64.AppImage
   ```
3. Run it.

*(Note: Forge expects `ffmpeg` to be installed on your system for audio operations).*

### KDE Integration
To register the app launcher shortcut and context menu action in Dolphin:
```bash
./scripts/install_kde.sh
```

## Why Forge?
*"Optimization is optional. Preservation is mandatory."*

Most image and audio compressors operate blindly. Forge was built because naive optimization breaks game scripts, dictionary keys, and dynamic asset lookups. Forge prioritizes game integrity above all else—it will choose to leave an asset uncompressed rather than risk making the game crash.

---
**License:** MIT
