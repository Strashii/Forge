# Changelog

All notable changes to this project will be documented in this file.

## [1.0.0] - 2026-07-23

### Added
- **Intelligent Image Optimization**: Lossless, PNG Quant (Aggressive/Conservative), and WebP conversion engines.
- **Intelligent Audio Optimization**: Seamless downmixing and bitrate reduction for OGG, MP3, and WAV assets.
- **Safe Workspace**: Non-destructive staging architecture ensuring the original project is completely untouched.
- **Reference Intelligence**: Dynamic analysis of `.rpy` scripts to safely rewrite references, skipping files that would break the game (Dynamic References, Concatenation, Identifiers).
- **Integrity Gates**: Post-optimization deep validation to guarantee the game structure and references remain valid (`ProjectIntegrityValidator`).
- **Fingerprinting & Idempotency**: History tracking using SHA-256 to skip already-optimized files.
- **Realistic Estimation**: Advanced simulation before optimization to give accurate savings predictions.
- **Adaptive Compression Strategies**: Automatically falls back to safer/lighter compression methods depending on the asset classification.
- **Standalone AppImage**: Zero-dependency portable executable containing Python, PySide6, and the complete environment.
- **Native KDE Integration**: Added Dolphin Service Menu integration and application launcher shortcuts.
- **Single Instance**: Prevent destructive collisions when launching multiple optimization tasks from the file manager.
- **Full GUI**: Sleek, modern PySide6-based User Interface with dark mode theme.

### Changed
- Shifted from a simple image compression script to a full-blown safety-first Ren'Py engine.
- Re-architected error handling to fail gracefully, cleanly wiping incomplete workspaces on cancellation.

### Fixed
- Fixed critical dictionary key rewrite bugs that caused runtime issues in complex games.
- Addressed unhandled edge-cases for Unicode paths and spaces on Linux.

*Created by Strashii*
