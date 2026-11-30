#!/bin/bash
# Build KC1WNO CAT Control for macOS: run tests, build the .app, and package a .dmg.
#
# Usage (from anywhere):
#   ./build_mac.sh                          # version from cat_control/__init__.py (or "dev")
#   ./build_mac.sh --version 0.2.0          # set the version (also saved in cat_control/__init__.py)
#   ./build_mac.sh --version 0.2.0-beta.1 --skip-tests
#
# Output: dist/KC1WNO CAT Control.app and KC1WNO-CAT-Control-<version>.dmg

set -euo pipefail                    # stop at the first error

APP_NAME="KC1WNO CAT Control"
SPEC_FILE="$APP_NAME.spec"
BUNDLE_ID="com.kc1wno.catcontrol"
INIT_FILE="cat_control/__init__.py"

# ---- Options ----
VERSION=""
VERSION_FROM_ARG=false
SKIP_TESTS=false

while [ $# -gt 0 ]; do
    case "$1" in
        -v|--version)
            if [ -z "${2:-}" ]; then
                echo "Error: --version needs a value, e.g. --version 0.2.0"
                exit 1
            fi
            VERSION="$2"
            VERSION_FROM_ARG=true
            shift 2
            ;;
        --skip-tests)
            SKIP_TESTS=true
            shift
            ;;
        -h|--help)
            sed -n '2,9p' "$0"
            exit 0
            ;;
        *)
            echo "Error: unknown option '$1' (use --help)"
            exit 1
            ;;
    esac
done

# Always run from the folder this script is in (the Code folder)
cd "$(dirname "$0")"

# Use the project's virtual environment, even if it isn't activated
if [ -x ".venv/bin/python" ]; then
    PYTHON=".venv/bin/python"
else
    echo "Error: .venv not found. Create it with: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
    exit 1
fi

# ---- Version ----
# From --version, otherwise from cat_control/__init__.py, otherwise "dev"
if [ -z "$VERSION" ]; then
    VERSION=$("$PYTHON" -c "import cat_control; print(getattr(cat_control, '__version__', 'dev'))" 2>/dev/null || echo "dev")
fi
VERSION="${VERSION#v}"               # accept "v0.2.0" too; files use "0.2.0"

# Only allow characters that are safe in file names and tags
if ! [[ "$VERSION" =~ ^[0-9A-Za-z.+-]+$ ]]; then
    echo "Error: invalid version '$VERSION' (use letters, numbers, '.', '-', '+')"
    exit 1
fi

# When --version was given, save it in cat_control/__init__.py so the app shows the same version.
# Keeps everything else in the file; replaces an existing __version__ line or adds one at the top.
if [ "$VERSION_FROM_ARG" = true ]; then
    "$PYTHON" - "$INIT_FILE" "$VERSION" <<'PYEOF'
import re, sys
from pathlib import Path

path, version = Path(sys.argv[1]), sys.argv[2]
text = path.read_text() if path.exists() else ""
line = f'__version__ = "{version}"'

if re.search(r'^__version__\s*=.*$', text, flags=re.M):
    text = re.sub(r'^__version__\s*=.*$', line, text, count=1, flags=re.M)
else:
    text = line + "\n" + text
path.write_text(text)
PYEOF
    echo "==> Set $INIT_FILE to version $VERSION"
fi

DMG_NAME="builds/KC1WNO-CAT-Control-$VERSION.dmg"

echo "==> Building $APP_NAME $VERSION"

# ---- 1. Tests ----
if [ "$SKIP_TESTS" = false ]; then
    echo "==> Running tests"
    "$PYTHON" -m pytest -q
else
    echo "==> Skipping tests"
fi

# ---- 2. Make sure PyInstaller is installed ----
"$PYTHON" -m pip install --quiet pyinstaller

# ---- 3. Build the .app (from the spec file if there is one) ----
echo "==> Building the app"
rm -rf build dist
if [ -f "$SPEC_FILE" ]; then
    "$PYTHON" -m PyInstaller --clean --noconfirm "$SPEC_FILE"
else
    "$PYTHON" -m PyInstaller --clean --noconfirm --windowed \
        --name "$APP_NAME" \
        --osx-bundle-identifier "$BUNDLE_ID" \
        --add-data "band_plans:band_plans" \
        --add-data "config.example.json:." \
        main.py
fi

if [ ! -d "dist/$APP_NAME.app" ]; then
    echo "Error: dist/$APP_NAME.app was not created"
    exit 1
fi

# ---- 4. Package the .dmg (app + Applications shortcut for drag-to-install) ----
echo "==> Creating $DMG_NAME"
rm -rf dmg_staging "$DMG_NAME"
mkdir dmg_staging
cp -R "dist/$APP_NAME.app" dmg_staging/
ln -s /Applications dmg_staging/Applications
hdiutil create -volname "$APP_NAME $VERSION" -srcfolder dmg_staging -ov -format UDZO "$DMG_NAME" > /dev/null
rm -rf dmg_staging

echo ""
echo "Done:"
echo "  App: dist/$APP_NAME.app"
echo "  DMG: $DMG_NAME ($(du -h "$DMG_NAME" | cut -f1))"
if [ "$VERSION_FROM_ARG" = true ]; then
    echo ""
    echo "Remember to commit $INIT_FILE and tag the release: git tag v$VERSION"
fi