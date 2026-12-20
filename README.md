# Focus42

A standalone, always-on-top desktop & GNOME Top Bar **Focus & Pomodoro** widget inspired by [xattendo-widget](https://github.com/ael-biss/xattendo-widget) — built with Python, GTK3, and Cairo. Zero local web servers, zero GNOME Shell extensions, zero `pip` dependencies.

## Features

- **GNOME Top-Bar Pill & Floating Mode**
  - Animated Cairo progress ring with breathing status dot
  - Live countdown (`MM:SS`) with optional finish ETA (`→ HH:MM`) and phase prefix
  - Color-coded states: **Cyan** (Focus), **Emerald** (Short Break), **Violet** (Long Break), **Amber** (Paused), **Red pulse** (Ending Soon)
  - Drag left/right in the top bar (or anywhere in floating mode); **Pin** icon locks position
  - Left-click toggles the Overview popup; right-click jumps straight into inline Settings
  - Auto-hides during fullscreen apps and screen lock

- **Hover-Interactive Overview Popup (`360px`)**
  - Quick mode switcher (**Focus / Short Break / Long Break**), **Start / Pause**, **+5m**, **Skip**, and inline task label input
  - Hover any card to reveal finish ETA, remaining daily goal, streak badge, and weekday labels
  - 7-segment weekly goal bar + dedicated **History** window with a 7-day bar chart and today's session log

- **Unified Inline 4-Tab Settings (`460px` width morph)**
  - **Timer**: Presets (`Classic 25/5`, `Deep 50/10`, `Sprint 15/3`, `Flow 45/15`), custom durations, rounds per cycle, auto-start breaks/focus, and **auto-pause on screen lock (`ft_lock`)**
  - **Goals**: Daily focus target, daily rounds goal, per-weekday custom targets (`Mon`–`Sun` tile grid), and off days
  - **Alerts**: Desktop notifications, pre-end red flash warning, synthesized chime sounds (5 presets + volume + Test button), and optional fullscreen-visible **Break Screen Overlay** with color swatches & Preview
  - **General**: Top Bar Mode toggle, quick position presets (`Left / Center / Right / Reset`), ETA & phase pill toggles, Quick Guide, Clear History, Quit

- **First-Time Quick Guide** — 3-slide walkthrough shown on first launch and reopenable from Settings.

## Run & Install

```bash
# Run from source
make run

# Run syntax check & automated unit tests
make test

# Build single-file bundle (dist/focus42.pyz)
make build

# Install standalone to ~/.local/bin/focus42 with autostart + app launcher
make install

# Uninstall
make uninstall
```

## Simulation Modes

Preview any state live without modifying your saved history:

```bash
make sim-focus
make sim-break
make sim-long
make sim-paused
make sim-warning
make sim-done
```

## Data Paths

- Config: `~/.config/focus42/config.json`
- History: `~/.config/focus42/history.json`
