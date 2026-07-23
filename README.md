# Forge 🚀

> **Forge is an intelligent asset optimization tool for Ren'Py projects.**
> 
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

- 🛡️ **Zero-Risk Staging:** Forge operates on an isolated copy of your game. Your original project remains completely untouched.
- 🔗 **Reference Intelligence:** Dynamically analyzes your Ren'Py scripts to understand exactly where and how images and audio files are used, ensuring no references are broken during compression.
- ⚙️ **Adaptive Optimization Strategies:** Intelligently switches between formats (WebP, lossy/lossless PNG, OGG, MP3) depending on the nature of the asset and its references.
- ✅ **Strict Integrity Gates:** Rigorous post-optimization validation ensures the internal structure and scripting logic remain pristine. If validation fails, Forge clearly rejects the optimization.
- 🐧 **Native Linux Integration:** Distributed as a portable `AppImage` with deep KDE Dolphin integration. Optimize games straight from your context menu!

## Installation (Linux)

Forge requires zero setup and no Python environment.

1. Download the latest `Forge-x86_64.AppImage`.
2. Mark it as executable:
   ```bash
   chmod +x Forge-x86_64.AppImage
   ```
3. Run the application!

### Optional KDE Integration
If you are on KDE Plasma, Forge includes a built-in integration script to add it to your application launcher and your Dolphin right-click menu:
```bash
./scripts/install_kde.sh
```

## "Optimization is optional. Preservation is mandatory."
Forge evolved from a simple script into a robust optimization engine. It exists to guarantee peace of mind: it will rather skip optimizing an asset than risk breaking your game.

---
**License:** MIT
