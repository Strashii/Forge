#!/bin/bash
set -e

echo "Installing Forge KDE Integration..."

APPIMAGE_PATH="$(realpath Forge-x86_64.AppImage)"
if [ ! -f "$APPIMAGE_PATH" ]; then
    echo "Error: Forge-x86_64.AppImage not found in the current directory."
    echo "Please run this script from the project root after building the AppImage."
    exit 1
fi

# Ensure directories exist
mkdir -p ~/.local/share/applications/
mkdir -p ~/.local/share/kio/servicemenus/
mkdir -p ~/.local/bin/

# Create a symlink to the AppImage in ~/.local/bin so it's globally executable
ln -sf "$APPIMAGE_PATH" ~/.local/bin/Forge-x86_64.AppImage

# Install Desktop File
cp dist/kde/forge.desktop ~/.local/share/applications/
# Install Dolphin Service Menu
cp dist/kde/forge-optimize.desktop ~/.local/share/kio/servicemenus/

# Update desktop databases
if command -v update-desktop-database &> /dev/null; then
    update-desktop-database ~/.local/share/applications/
fi

echo "✅ KDE Integration installed successfully!"
echo "   - You can now find 'Forge' in your application launcher."
echo "   - Right-click any folder in Dolphin and select 'Forge — Optimize Game'."
