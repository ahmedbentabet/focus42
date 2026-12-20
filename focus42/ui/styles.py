"""Obsidian Dynamic Island GTK3 CSS theme for Focus42."""

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk

CSS_BYTES = b"""
* {
    font-family: "SF Pro Display", "Inter", "JetBrains Mono", "JetBrainsMono Nerd Font", "Ubuntu", "DejaVu Sans", sans-serif;
}

window.focus42-transparent {
    background-color: transparent;
}

/* ==================== Top-Bar & Floating Pill ==================== */
.focus42-pill {
    background-color: #000000;
    background-image: linear-gradient(180deg, rgba(255, 255, 255, 0.085) 0%, rgba(255, 255, 255, 0.015) 28%, rgba(0, 0, 0, 0.0) 100%);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 999px;
    padding: 5px 14px;
    margin: 6px 9px 9px 9px;
    color: #F5F5F7;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.16),
                0 6px 18px rgba(0, 0, 0, 0.62),
                0 2px 6px rgba(0, 0, 0, 0.44);
    transition: background-color 220ms ease,
                border-color 220ms ease,
                padding 220ms cubic-bezier(0.22, 1.0, 0.36, 1.0),
                box-shadow 220ms ease;
}

.focus42-pill:hover,
.focus42-pill.pill-hover {
    background-color: #07080B;
    border-color: rgba(56, 189, 248, 0.58);
    padding: 5px 17px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.22),
                0 8px 22px rgba(0, 0, 0, 0.72),
                0 0 12px rgba(56, 189, 248, 0.24);
}

.focus42-pill.island-expanded {
    background-color: #06080C;
    border-color: rgba(56, 189, 248, 0.68);
    padding: 5px 17px;
}

.focus42-pill.top-bar-mode {
    border-radius: 999px;
    padding: 2px 12px;
    margin: 0px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.16);
}

.focus42-pill.top-bar-mode:hover,
.focus42-pill.top-bar-mode.pill-hover,
.focus42-pill.top-bar-mode.island-expanded {
    padding: 2px 15px;
}

/* Break (Emerald) */
.focus42-pill.phase-break {
    background-color: #021208;
    border-color: rgba(48, 209, 88, 0.56);
    box-shadow: inset 0 1px 0 rgba(172, 240, 201, 0.22),
                0 6px 18px rgba(0, 0, 0, 0.62),
                0 0 10px rgba(48, 209, 88, 0.18);
}

.focus42-pill.phase-break:hover,
.focus42-pill.phase-break.pill-hover {
    border-color: #30D158;
}

/* Long Break (Violet) */
.focus42-pill.phase-long {
    background-color: #0F0B1F;
    border-color: rgba(167, 139, 250, 0.56);
    box-shadow: inset 0 1px 0 rgba(196, 181, 253, 0.20),
                0 6px 18px rgba(0, 0, 0, 0.62),
                0 0 10px rgba(167, 139, 250, 0.18);
}

.focus42-pill.phase-long:hover,
.focus42-pill.phase-long.pill-hover {
    border-color: #A78BFA;
}

/* Paused (Amber) */
.focus42-pill.state-paused {
    background-color: #140F02;
    border-color: rgba(255, 214, 10, 0.50);
    box-shadow: inset 0 1px 0 rgba(255, 214, 10, 0.20),
                0 6px 18px rgba(0, 0, 0, 0.62);
}

.focus42-pill.state-paused:hover,
.focus42-pill.state-paused.pill-hover {
    border-color: #FFD60A;
}

/* Warning Flash (Apple Red) */
.focus42-pill.warning-mode {
    background-color: #210709;
    border-color: #FF453A;
    box-shadow: inset 0 1px 0 rgba(255, 69, 58, 0.35),
                0 0 16px rgba(255, 69, 58, 0.40);
}

.focus42-pill.warning-mode.warning-flash-on {
    background-color: #D70015;
    border-color: #FF9F9A;
}

.focus42-pill.warning-mode.warning-flash-on .focus42-pill-time,
.focus42-pill.warning-mode.warning-flash-on .focus42-pill-phase,
.focus42-pill.warning-mode.warning-flash-on .focus42-pill-eta,
.focus42-pill.warning-mode.warning-flash-on .focus42-pill-sep {
    color: #FFFFFF;
}

.focus42-pill-phase {
    font-weight: 700;
    font-size: 11px;
    color: #38BDF8;
}

.focus42-pill.phase-break .focus42-pill-phase,
.focus42-pill.phase-break .focus42-pill-eta {
    color: #30D158;
}

.focus42-pill.phase-long .focus42-pill-phase,
.focus42-pill.phase-long .focus42-pill-eta {
    color: #A78BFA;
}

.focus42-pill.state-paused .focus42-pill-phase {
    color: #FFD60A;
}

.focus42-pill-sep {
    color: rgba(255, 255, 255, 0.22);
    font-size: 11px;
}

.focus42-pill-time {
    font-family: "JetBrains Mono", "Ubuntu Mono", "DejaVu Sans Mono", monospace;
    font-weight: 700;
    font-size: 12.5px;
    color: #F5F5F7;
}

.focus42-pill.top-bar-mode .focus42-pill-time {
    font-size: 11.5px;
}

.focus42-pill-eta {
    font-family: "JetBrains Mono", "Ubuntu Mono", "DejaVu Sans Mono", monospace;
    font-weight: 600;
    font-size: 11px;
    color: #38BDF8;
}

.focus42-pill.top-bar-mode .focus42-pill-eta {
    font-size: 10.5px;
}

/* ==================== Popup Card Shell ==================== */
.focus42-card {
    background-color: #050507;
    background-image: linear-gradient(180deg, rgba(255, 255, 255, 0.045) 0%, rgba(255, 255, 255, 0.008) 12%, rgba(0, 0, 0, 0.0) 100%);
    border: 1px solid rgba(255, 255, 255, 0.13);
    border-radius: 26px;
    padding: 0px;
    margin: 8px 12px 16px 12px;
    color: #F5F5F7;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12),
                0 16px 38px rgba(0, 0, 0, 0.72),
                0 4px 12px rgba(0, 0, 0, 0.50);
}

.focus42-card-body {
    padding: 15px 15px 12px 15px;
}

.focus42-badge {
    background-color: #F5F5F7;
    color: #000000;
    font-weight: 900;
    font-size: 12.5px;
    border-radius: 12px;
    padding: 7px 8px;
    box-shadow: 0 2px 8px rgba(255, 255, 255, 0.14);
}

.focus42-title {
    font-weight: 700;
    font-size: 15px;
    color: #F5F5F7;
}

.focus42-version-tag {
    font-family: "JetBrains Mono", "Ubuntu Mono", "DejaVu Sans Mono", monospace;
    font-size: 9.5px;
    font-weight: 600;
    color: #A1A1AA;
    background-color: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 999px;
    padding: 1px 7px;
}

.focus42-subtitle {
    font-family: "JetBrains Mono", "Ubuntu Mono", "DejaVu Sans Mono", monospace;
    font-size: 11px;
    color: #8E8E93;
}

.focus42-status-pill {
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.3px;
    padding: 3px 9px;
    border-radius: 999px;
    border: 1px solid rgba(255, 255, 255, 0.10);
    background-color: rgba(255, 255, 255, 0.06);
    color: #A1A1AA;
}

.focus42-status-pill.status-focus {
    background-color: rgba(56, 189, 248, 0.14);
    border-color: rgba(56, 189, 248, 0.38);
    color: #38BDF8;
}

.focus42-status-pill.status-break {
    background-color: rgba(48, 209, 88, 0.14);
    border-color: rgba(48, 209, 88, 0.38);
    color: #30D158;
}

.focus42-status-pill.status-long {
    background-color: rgba(167, 139, 250, 0.14);
    border-color: rgba(167, 139, 250, 0.40);
    color: #A78BFA;
}

.focus42-status-pill.status-paused {
    background-color: rgba(255, 214, 10, 0.14);
    border-color: rgba(255, 214, 10, 0.42);
    color: #FFD60A;
}

.focus42-header-icon-btn {
    background-image: none;
    background-color: rgba(255, 255, 255, 0.06);
    color: #D4D4D8;
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 999px;
    padding: 0px;
    min-height: 29px;
    min-width: 29px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
    transition: background-color 180ms ease, border-color 180ms ease, color 180ms ease;
}

.focus42-header-icon-btn:hover {
    background-color: rgba(255, 255, 255, 0.13);
    border-color: rgba(56, 189, 248, 0.55);
    color: #FFFFFF;
}

.focus42-header-icon-btn.pinned {
    color: #38BDF8;
    background-color: rgba(56, 189, 248, 0.16);
    border-color: rgba(56, 189, 248, 0.50);
}

/* ==================== Hover Cards & Hero ==================== */
.focus42-hover-card {
    background-color: #111318;
    background-image: linear-gradient(180deg, rgba(255, 255, 255, 0.038) 0%, rgba(255, 255, 255, 0.0) 40%);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 18px;
    padding: 12px 14px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.07);
    transition: background-color 180ms ease, border-color 180ms ease, box-shadow 180ms ease;
}

.focus42-hover-card.hovered {
    background-color: #171A21;
    border-color: rgba(56, 189, 248, 0.38);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12),
                0 6px 16px rgba(0, 0, 0, 0.36);
}

.focus42-hero-card {
    background-color: #111318;
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 18px;
    padding: 13px 14px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.07);
}

.focus42-hero-card.phase-break {
    background-color: #06180D;
    border-color: rgba(48, 209, 88, 0.40);
}

.focus42-hero-card.phase-long {
    background-color: #120D24;
    border-color: rgba(167, 139, 250, 0.40);
}

.focus42-hero-card.state-paused {
    background-color: #181304;
    border-color: rgba(255, 214, 10, 0.40);
}

.focus42-hero-card.warning-mode {
    background-color: #21080B;
    border-color: rgba(255, 69, 58, 0.65);
}

.focus42-hero-clock {
    font-family: "JetBrains Mono", "Ubuntu Mono", "DejaVu Sans Mono", monospace;
    font-size: 36px;
    font-weight: 800;
    color: #F5F5F7;
}

.focus42-round-pill {
    font-family: "JetBrains Mono", "Ubuntu Mono", "DejaVu Sans Mono", monospace;
    font-size: 10.5px;
    font-weight: 700;
    color: #38BDF8;
    background-color: rgba(56, 189, 248, 0.12);
    border: 1px solid rgba(56, 189, 248, 0.30);
    border-radius: 999px;
    padding: 2px 9px;
}

.focus42-panel-label {
    font-size: 11.5px;
    font-weight: 500;
    color: #A1A1AA;
}

.focus42-card-primary {
    font-size: 14px;
    color: #F5F5F7;
}

.focus42-big-metric {
    font-size: 21px;
    font-weight: 800;
    color: #F5F5F7;
}

.focus42-card-meta {
    font-size: 11.5px;
    font-weight: 600;
    color: #D4D4D8;
}

.focus42-card-meta.accent {
    color: #38BDF8;
}

.focus42-card-meta.done {
    color: #30D158;
}

.focus42-live-status {
    font-family: "JetBrains Mono", "Ubuntu Mono", "DejaVu Sans Mono", monospace;
    font-size: 11px;
    font-weight: 700;
    color: #30D158;
}

.focus42-live-status.focus {
    color: #38BDF8;
}

.focus42-live-status.long {
    color: #A78BFA;
}

.focus42-live-status.paused {
    color: #FFD60A;
}

.focus42-live-status.idle {
    color: #8E8E93;
}

.focus42-hover-badge-green {
    background-color: rgba(48, 209, 88, 0.14);
    border: 1px solid rgba(48, 209, 88, 0.38);
    color: #30D158;
    border-radius: 999px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
}

.focus42-hover-badge-blue {
    background-color: rgba(56, 189, 248, 0.14);
    border: 1px solid rgba(56, 189, 248, 0.38);
    color: #38BDF8;
    border-radius: 999px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
}

.focus42-hover-badge-violet {
    background-color: rgba(167, 139, 250, 0.14);
    border: 1px solid rgba(167, 139, 250, 0.38);
    color: #A78BFA;
    border-radius: 999px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
}

.focus42-hover-badge-amber {
    background-color: rgba(255, 214, 10, 0.14);
    border: 1px solid rgba(255, 214, 10, 0.40);
    color: #FFD60A;
    border-radius: 999px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 700;
}

/* ==================== Controls & Buttons ==================== */
.focus42-segmented {
    background-color: #090A0D;
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 999px;
    padding: 2px;
}

.focus42-seg-btn {
    background-image: none;
    background-color: transparent;
    color: #8E8E93;
    border: none;
    border-radius: 999px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 600;
    box-shadow: none;
    transition: background-color 180ms ease, color 180ms ease;
}

.focus42-seg-btn:hover {
    color: #F5F5F7;
}

.focus42-seg-btn.active {
    background-color: #F5F5F7;
    color: #000000;
    font-weight: 700;
}

.focus42-primary-btn {
    background-image: none;
    background-color: #38BDF8;
    color: #04121D;
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 999px;
    padding: 7px 16px;
    font-size: 12.5px;
    font-weight: 700;
    box-shadow: 0 4px 14px rgba(56, 189, 248, 0.28);
    transition: background-color 160ms ease, box-shadow 160ms ease;
}

.focus42-primary-btn:hover {
    background-color: #7DD3FC;
}

.focus42-primary-btn.phase-break {
    background-color: #30D158;
    color: #031509;
    box-shadow: 0 4px 14px rgba(48, 209, 88, 0.26);
}

.focus42-primary-btn.phase-long {
    background-color: #A78BFA;
    color: #100826;
    box-shadow: 0 4px 14px rgba(167, 139, 250, 0.26);
}

.focus42-primary-btn.running {
    background-color: #FFD60A;
    color: #191202;
    box-shadow: 0 4px 14px rgba(255, 214, 10, 0.24);
}

.focus42-secondary-btn {
    background-image: none;
    background-color: rgba(255, 255, 255, 0.06);
    color: #E4E4E7;
    border: 1px solid rgba(255, 255, 255, 0.11);
    border-radius: 999px;
    padding: 6px 12px;
    font-size: 11.5px;
    font-weight: 600;
    box-shadow: none;
    transition: background-color 160ms ease, border-color 160ms ease;
}

.focus42-secondary-btn:hover {
    background-color: rgba(255, 255, 255, 0.12);
    border-color: rgba(56, 189, 248, 0.48);
    color: #FFFFFF;
}

.focus42-danger-btn {
    background-image: none;
    background-color: rgba(255, 69, 58, 0.14);
    color: #FF6961;
    border: 1px solid rgba(255, 69, 58, 0.36);
    border-radius: 999px;
    padding: 6px 12px;
    font-size: 11.5px;
    font-weight: 600;
    box-shadow: none;
}

.focus42-danger-btn:hover {
    background-color: rgba(255, 69, 58, 0.25);
    color: #FFFFFF;
}

.focus42-task-entry {
    background-image: none;
    background-color: #090A0D;
    color: #F5F5F7;
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 12px;
    padding: 6px 10px;
    font-size: 12px;
    caret-color: #38BDF8;
}

.focus42-task-entry:focus {
    border-color: rgba(56, 189, 248, 0.58);
}

/* ==================== Bottom Nav ==================== */
.focus42-bottom-nav {
    background-color: #08090C;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 0px 0px 25px 25px;
    padding: 6px 10px 7px 10px;
}

.focus42-nav-btn {
    background-image: none;
    background-color: transparent;
    color: #8E8E93;
    border: 1px solid transparent;
    border-radius: 999px;
    padding: 7px 10px;
    margin: 0px 3px;
    font-size: 12px;
    font-weight: 600;
    box-shadow: none;
    transition: background-color 200ms ease, color 180ms ease;
}

.focus42-nav-btn:hover {
    color: #F5F5F7;
    background-color: rgba(255, 255, 255, 0.06);
}

.focus42-nav-btn.active {
    color: #F5F5F7;
    background-color: rgba(255, 255, 255, 0.12);
    border-color: rgba(255, 255, 255, 0.14);
}

/* ==================== Settings Panel ==================== */
.focus42-section {
    background-color: #111318;
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 16px;
    padding: 12px 13px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05);
}

.focus42-section-title {
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.7px;
    color: #8E8E93;
}

.focus42-field-label {
    font-size: 12.5px;
    font-weight: 600;
    color: #F5F5F7;
}

.focus42-hint {
    font-size: 11px;
    color: #8E8E93;
}

.focus42-settings-tabs {
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    background-color: #050507;
    padding: 0 8px;
}

.focus42-settings-tab-btn {
    background-image: none;
    background-color: transparent;
    color: #8E8E93;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0px;
    padding: 8px 6px;
    font-size: 12px;
    font-weight: 600;
    box-shadow: none;
}

.focus42-settings-tab-btn:hover {
    color: #F5F5F7;
}

.focus42-settings-tab-btn.active {
    color: #38BDF8;
    border-bottom: 2px solid #38BDF8;
}

.focus42-stepper {
    background-color: #090A0D;
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 999px;
    padding: 1px 4px;
}

.focus42-stepper-btn {
    background-image: none;
    background-color: transparent;
    color: #8E8E93;
    border: none;
    border-radius: 999px;
    padding: 2px 7px;
    min-width: 22px;
    min-height: 22px;
    font-size: 13px;
    font-weight: 700;
    box-shadow: none;
}

.focus42-stepper-btn:hover {
    background-color: rgba(255, 255, 255, 0.10);
    color: #38BDF8;
}

.focus42-stepper-val {
    font-family: "JetBrains Mono", "Ubuntu Mono", "DejaVu Sans Mono", monospace;
    font-size: 12px;
    font-weight: 700;
    color: #F5F5F7;
    padding: 0 6px;
}

.focus42-day-tile {
    background-image: none;
    background-color: #090A0D;
    color: #F5F5F7;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 6px 3px;
    box-shadow: none;
}

.focus42-day-tile:hover {
    background-color: #161922;
    border-color: rgba(56, 189, 248, 0.42);
}

.focus42-day-tile.selected {
    background-color: rgba(56, 189, 248, 0.14);
    border-color: #38BDF8;
}

.focus42-day-tile.off {
    background-color: #07080B;
    border-color: rgba(255, 255, 255, 0.05);
}

.focus42-day-tile-name {
    font-size: 10px;
    font-weight: 600;
    color: #8E8E93;
}

.focus42-day-tile-val {
    font-family: "JetBrains Mono", "Ubuntu Mono", "DejaVu Sans Mono", monospace;
    font-size: 10.5px;
    font-weight: 700;
    color: #F5F5F7;
}

.focus42-day-tile.off .focus42-day-tile-val {
    color: #52525B;
}

.focus42-day-tile.custom .focus42-day-tile-name {
    color: #38BDF8;
}

.focus42-summary-strip {
    background-color: rgba(56, 189, 248, 0.10);
    border: 1px solid rgba(56, 189, 248, 0.34);
    border-radius: 12px;
    padding: 7px 10px;
    font-size: 11.5px;
    font-weight: 600;
    color: #7DD3FC;
}

.focus42-color-circle {
    background-image: none;
    background-color: transparent;
    border: 2px solid transparent;
    border-radius: 999px;
    padding: 2px;
    min-height: 24px;
    min-width: 24px;
    box-shadow: none;
}

.focus42-color-circle.active {
    border-color: #F5F5F7;
}

.focus42-inset-row {
    background-color: #090A0D;
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 12px;
    padding: 8px 11px;
}

.focus42-settings-footer {
    background-color: #08090C;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding: 10px 14px;
}

switch {
    background-color: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 999px;
    min-width: 38px;
    min-height: 22px;
}

switch:checked {
    background-color: #38BDF8;
    border-color: #38BDF8;
}

switch slider {
    background-color: #FFFFFF;
    border-radius: 999px;
    min-width: 16px;
    min-height: 16px;
    margin: 2px;
}

scale trough {
    background-color: rgba(255, 255, 255, 0.14);
    border-radius: 999px;
    min-height: 6px;
}

scale highlight {
    background-color: #38BDF8;
    border-radius: 999px;
}

scale slider {
    background-color: #FFFFFF;
    border: 2px solid #38BDF8;
    border-radius: 999px;
    min-width: 14px;
    min-height: 14px;
}

combobox button {
    background-image: none;
    background-color: #090A0D;
    color: #F5F5F7;
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 11.5px;
    box-shadow: none;
}

/* History & Onboarding */
.focus42-history-row {
    background-color: #090A0D;
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 12px;
    padding: 8px 11px;
}

.focus42-bullet {
    color: #38BDF8;
    font-weight: 800;
}

.focus42-dot-active {
    background-color: #38BDF8;
    border-radius: 999px;
    min-width: 22px;
    min-height: 7px;
}

.focus42-dot-idle {
    background-color: rgba(255, 255, 255, 0.18);
    border-radius: 999px;
    min-width: 7px;
    min-height: 7px;
}
"""


def install_css() -> None:
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS_BYTES)
    screen = Gdk.Screen.get_default()
    if screen is not None:
        Gtk.StyleContext.add_provider_for_screen(
            screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )


def enable_rgba(window: Gtk.Window) -> None:
    window.set_app_paintable(True)
    screen = window.get_screen()
    visual = screen.get_rgba_visual()
    if visual is not None and screen.is_composited():
        window.set_visual(visual)
