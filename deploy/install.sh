#!/usr/bin/env bash
set -e

echo "Installing Forge (v0.9.1)..."

# Ensure we are in the project root
cd "$(dirname "$0")/.."
PROJECT_ROOT=$(pwd)

echo "1. Checking dependencies..."

if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed."
    exit 1
fi

if [ ! -d "venv" ]; then
    echo "❌ Error: Virtual environment 'venv' not found."
    echo "Please create it and install dependencies: python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# Check if PySide6 is installed in the venv
if ! ./venv/bin/python -c "import PySide6" &> /dev/null; then
    echo "❌ Error: PySide6 is not installed in the virtual environment."
    echo "Forge could not be installed because PySide6 is missing. Run: pip install -r requirements.txt"
    exit 1
fi

echo "✅ Dependencies satisfied."

# Define paths
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
SERVICE_MENU_DIR_6="$HOME/.local/share/kio/servicemenus"
SERVICE_MENU_DIR_5="$HOME/.local/share/kservices5/ServiceMenus"

if [ ! -d "$BIN_DIR" ]; then
    echo "Creating $BIN_DIR..."
    mkdir -p "$BIN_DIR"
fi
mkdir -p "$APP_DIR"
mkdir -p "$ICON_DIR"

echo "2. Installing forge CLI..."
cat << 'EOF' > "$BIN_DIR/forge"
#!/usr/bin/env bash
PROJECT_DIR="YOUR_PROJECT_DIR_HERE"
source "$PROJECT_DIR/venv/bin/activate"
export PYTHONPATH="$PROJECT_DIR/src:$PYTHONPATH"
python "$PROJECT_DIR/src/renpyforge/cli/main.py" "$@"
EOF
sed -i "s|YOUR_PROJECT_DIR_HERE|$PROJECT_ROOT|g" "$BIN_DIR/forge"
chmod +x "$BIN_DIR/forge"

echo "3. Installing desktop entry..."
cp "$PROJECT_ROOT/deploy/forge.desktop" "$APP_DIR/"
sed -i "s|^Exec=forge %f|Exec=$BIN_DIR/forge %f|g" "$APP_DIR/forge.desktop"
chmod +x "$APP_DIR/forge.desktop"

echo "4. Installing icon..."
cp "$PROJECT_ROOT/deploy/forge.svg" "$ICON_DIR/forge.svg"

echo "5. Installing Dolphin service menu..."
# Prioritize KDE Plasma 6
if [ -d "$HOME/.local/share/kio" ] || command -v kio &> /dev/null || [ -d "$HOME/.config/kdeglobals" ]; then
    mkdir -p "$SERVICE_MENU_DIR_6"
    cp "$PROJECT_ROOT/deploy/forge-servicemenu.desktop" "$SERVICE_MENU_DIR_6/"
    sed -i "s|^Exec=forge %f|Exec=$BIN_DIR/forge %f|g" "$SERVICE_MENU_DIR_6/forge-servicemenu.desktop"
    chmod +x "$SERVICE_MENU_DIR_6/forge-servicemenu.desktop"
    echo "✅ Installed Service Menu for KDE Plasma 6."
else
    # Fallback to Plasma 5 only if needed
    mkdir -p "$SERVICE_MENU_DIR_5"
    cp "$PROJECT_ROOT/deploy/forge-servicemenu.desktop" "$SERVICE_MENU_DIR_5/"
    sed -i "s|^Exec=forge %f|Exec=$BIN_DIR/forge %f|g" "$SERVICE_MENU_DIR_5/forge-servicemenu.desktop"
    chmod +x "$SERVICE_MENU_DIR_5/forge-servicemenu.desktop"
    echo "✅ Installed Service Menu for KDE Plasma 5."
fi

# Update desktop databases if possible
if command -v update-desktop-database &> /dev/null; then
    update-desktop-database "$APP_DIR"
fi

echo ""
echo "✅ Forge successfully installed!"
echo "You can now right-click a game folder in Dolphin and select 'Forge — Optimize Game',"
echo "or run 'forge' from your terminal."
