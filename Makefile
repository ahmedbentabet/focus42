# ==============================================================================
# Focus42 — Standalone Dynamic Island Focus & Pomodoro Widget
# Zero local web servers, zero GNOME Shell extensions
# ==============================================================================

BIN_DIR          := $(HOME)/.local/bin
INSTALL_BIN      := $(BIN_DIR)/focus42
DATA_DIR         := $(HOME)/.local/share/focus42
AUTOSTART_DIR    := $(HOME)/.config/autostart
AUTOSTART_FILE   := $(AUTOSTART_DIR)/focus42.desktop
APPLICATIONS_DIR := $(HOME)/.local/share/applications
DESKTOP_FILE     := $(APPLICATIONS_DIR)/focus42.desktop
ICON_PATH        := $(DATA_DIR)/assets/focus42.svg
BUNDLE           := dist/focus42.pyz

.PHONY: all build install uninstall run stop check test sim-focus sim-break sim-long sim-paused sim-warning sim-done help

all: run

build:
	@python3 scripts/build_bundle.py

install: build
	@mkdir -p "$(BIN_DIR)" "$(AUTOSTART_DIR)" "$(APPLICATIONS_DIR)" "$(DATA_DIR)/assets"
	@cp -f "$(BUNDLE)" "$(INSTALL_BIN)"
	@chmod +x "$(INSTALL_BIN)"
	@cp -f assets/*.svg "$(DATA_DIR)/assets/"
	@printf '[Desktop Entry]\nType=Application\nName=Focus42\nComment=Standalone Focus & Pomodoro Desktop Widget\nExec=%s\nIcon=%s\nTerminal=false\nX-GNOME-Autostart-enabled=true\n' "$(INSTALL_BIN)" "$(ICON_PATH)" > "$(AUTOSTART_FILE)"
	@python3 -c 'import sys; from focus42.services.desktop_entry import ensure_desktop_entry, quote_desktop_exec_arg; ensure_desktop_entry(desktop_file=sys.argv[1], exec_cmd=quote_desktop_exec_arg(sys.argv[2]), icon_path=sys.argv[3])' "$(DESKTOP_FILE)" "$(INSTALL_BIN)" "$(ICON_PATH)"
	@pkill -f "focus42/[r]un.py" 2>/dev/null || true
	@pkill -f "\.local/bin/[f]ocus42" 2>/dev/null || true
	@nohup "$(INSTALL_BIN)" >/dev/null 2>&1 </dev/null &
	@echo "✔ Installed Focus42 to $(INSTALL_BIN)"
	@echo "✔ Autostart enabled at $(AUTOSTART_FILE)"

uninstall:
	@pkill -f "\.local/bin/[f]ocus42" 2>/dev/null || true
	@pkill -f "focus42/[r]un.py" 2>/dev/null || true
	@rm -f "$(INSTALL_BIN)" "$(AUTOSTART_FILE)" "$(DESKTOP_FILE)"
	@rm -rf "$(DATA_DIR)"
	@echo "✔ Uninstalled Focus42."

run:
	@pkill -f "focus42/[r]un.py" 2>/dev/null || true
	@pkill -f "\.local/bin/[f]ocus42" 2>/dev/null || true
	@nohup python3 "$(CURDIR)/run.py" >/dev/null 2>&1 </dev/null &
	@echo "✔ Focus42 started from source!"

stop:
	@pkill -f "focus42/[r]un.py" 2>/dev/null || true
	@pkill -f "\.local/bin/[f]ocus42" 2>/dev/null || true
	@echo "✔ Focus42 stopped."

check:
	@python3 -m compileall -q run.py focus42 scripts/build_bundle.py
	@echo "✔ Syntax check passed."

test: check
	@python3 -m unittest discover -s tests -v

sim-focus:
	@pkill -f "focus42/[r]un.py" 2>/dev/null || true
	@nohup python3 "$(CURDIR)/run.py" --simulate focus >/dev/null 2>&1 </dev/null &
	@echo "✔ Simulating active Focus session..."

sim-break:
	@pkill -f "focus42/[r]un.py" 2>/dev/null || true
	@nohup python3 "$(CURDIR)/run.py" --simulate break >/dev/null 2>&1 </dev/null &
	@echo "✔ Simulating Short Break (emerald pill)..."

sim-long:
	@pkill -f "focus42/[r]un.py" 2>/dev/null || true
	@nohup python3 "$(CURDIR)/run.py" --simulate long_break >/dev/null 2>&1 </dev/null &
	@echo "✔ Simulating Long Break (violet pill)..."

sim-paused:
	@pkill -f "focus42/[r]un.py" 2>/dev/null || true
	@nohup python3 "$(CURDIR)/run.py" --simulate paused >/dev/null 2>&1 </dev/null &
	@echo "✔ Simulating Paused timer (amber pill)..."

sim-warning:
	@pkill -f "focus42/[r]un.py" 2>/dev/null || true
	@nohup python3 "$(CURDIR)/run.py" --simulate warning >/dev/null 2>&1 </dev/null &
	@echo "✔ Simulating pre-end warning flash (red pulse)..."

sim-done:
	@pkill -f "focus42/[r]un.py" 2>/dev/null || true
	@nohup python3 "$(CURDIR)/run.py" --simulate done >/dev/null 2>&1 </dev/null &
	@echo "✔ Simulating daily goal reached..."

help:
	@echo "Available commands:"
	@echo "  make run         - Run Focus42 from source"
	@echo "  make stop        - Stop running widget"
	@echo "  make build       - Build dist/focus42.pyz bundle"
	@echo "  make install     - Build & install to ~/.local/bin/focus42 + autostart"
	@echo "  make uninstall   - Remove installed app & autostart"
	@echo "  make test        - Run syntax checks & unit tests"
	@echo "  make sim-focus   - Simulate active Focus round"
	@echo "  make sim-break   - Simulate Short Break (emerald)"
	@echo "  make sim-long    - Simulate Long Break (violet)"
	@echo "  make sim-paused  - Simulate Paused timer (amber)"
	@echo "  make sim-warning - Simulate ending-soon red flash"
	@echo "  make sim-done    - Simulate daily goal reached"
