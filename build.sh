#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

echo "==> Checking dependencies..."

for cmd in g++ pkg-config; do
    command -v "$cmd" >/dev/null 2>&1 || { echo "Missing: $cmd"; exit 1; }
done

pkg-config --exists Qt5Widgets 2>/dev/null || {
    echo "Qt5Widgets (qtbase5-dev) not found."
    echo "  Install: sudo apt install qtbase5-dev"
    exit 1
}

pkg-config --exists qtermwidget5 2>/dev/null || {
    echo "qtermwidget5 (libqtermwidget5-1-dev) not found."
    echo "  Install: sudo apt install libqtermwidget5-1-dev libutf8proc-dev"
    exit 1
}

python3 -c "from PyQt5.QtWidgets import QApplication" 2>/dev/null || {
    echo "PyQt5 not found. Install: sudo apt install python3-pyqt5"
    exit 1
}

echo "==> Compiling terminal bridge..."
g++ -shared -fPIC -o src/libtermbridge.so src/termbridge.cpp \
    $(pkg-config --cflags --libs Qt5Widgets) \
    $(pkg-config --cflags --libs qtermwidget5) \
    -fPIC

echo "==> Running syntax check..."
python3 -m py_compile src/main.py
python3 -m py_compile src/main_window.py
python3 -m py_compile src/lxc_backend.py
python3 -m py_compile src/wizard.py
python3 -m py_compile src/terminal.py
python3 -m py_compile src/__main__.py

echo "==> Done!"
echo ""
echo "To run: ./bin/cont-manager"
echo "Or:    python3 -m src"
