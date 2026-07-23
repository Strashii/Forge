#!/bin/bash
set -e

echo "Building Forge AppImage..."

# 1. Install packaging and project dependencies
pip install pyinstaller --break-system-packages
pip install . --break-system-packages

# 2. Build with PyInstaller
echo "Running PyInstaller..."
# Remove old build
rm -rf build dist

# The entry point is src/renpyforge/cli/main.py
python -m PyInstaller --name Forge --windowed --noconfirm \
    --add-data "src/renpyforge:renpyforge" \
    --hidden-import "PySide6" \
    --hidden-import "PIL" \
    src/renpyforge/cli/main.py

# 3. Download appimagetool if not exists
if [ ! -f "appimagetool-x86_64.AppImage" ]; then
    echo "Downloading appimagetool..."
    wget -q https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage
    chmod +x appimagetool-x86_64.AppImage
fi

# 4. Prepare AppDir
echo "Preparing AppDir..."
APPDIR="dist/Forge.AppDir"
mkdir -p "$APPDIR/usr/bin"
mkdir -p "$APPDIR/usr/share/applications"
mkdir -p "$APPDIR/usr/share/icons/hicolor/256x256/apps"

# Copy PyInstaller output to usr/bin
cp -r dist/Forge/* "$APPDIR/usr/bin/"

# Create a simple wrapper script as AppRun
cat << 'EOF' > "$APPDIR/AppRun"
#!/bin/bash
HERE="$(dirname "$(readlink -f "${0}")")"
export PATH="$HERE/usr/bin:$PATH"
export LD_LIBRARY_PATH="$HERE/usr/bin:$LD_LIBRARY_PATH"
exec "$HERE/usr/bin/Forge" "$@"
EOF
chmod +x "$APPDIR/AppRun"

# Create .desktop file
cat << 'EOF' > "$APPDIR/forge.desktop"
[Desktop Entry]
Name=Forge
Version=1.0
Comment=Make your game smaller. Without breaking it. Created by Strashii.
Exec=Forge %f
Icon=forge
Terminal=false
Type=Application
Categories=Development;Utility;
EOF
cp "$APPDIR/forge.desktop" "$APPDIR/usr/share/applications/"

# Create a dummy icon if one doesn't exist
# We will use an empty png or generate one
if [ ! -f "forge.png" ]; then
    echo "Creating dummy icon..."
    touch "forge.png"
    # Actually need a real png format for appimagetool not to complain
    echo "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=" | base64 -d > forge.png
fi

cp forge.png "$APPDIR/forge.png"
cp forge.png "$APPDIR/.DirIcon"
cp forge.png "$APPDIR/usr/share/icons/hicolor/256x256/apps/forge.png"

# 5. Build AppImage
echo "Packaging AppImage..."
# Extract appimagetool to run it without FUSE issues on some systems
./appimagetool-x86_64.AppImage --appimage-extract
./squashfs-root/AppRun "$APPDIR" Forge-x86_64.AppImage

echo "✅ AppImage created: Forge-x86_64.AppImage"
