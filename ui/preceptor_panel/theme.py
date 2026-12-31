"""Obsidian/Crimson tokens for the Preceptor Panel."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtGui import QColor

BG = "#171A20"
CARD = "#11141B"
HAIRLINE = "#2B3242"
ACCENT = "#D11F2C"
TEXT = "#ECEAE4"
TEXT_STRONG = "#F8FAFC"
MUTED = "#94A0B4"
EYEBROW = "#E02432"

LOGO_PNG = Path("/usr/share/icons/hicolor/512x512/apps/preceptor-logo.png")
LOGO_SVG = Path("/usr/share/icons/hicolor/scalable/apps/preceptor-logo.svg")

STYLESHEET = """
QMainWindow, QWidget {
    background-color: #171A20;
    color: #ECEAE4;
    font-family: 'Noto Sans', sans-serif;
    font-size: 12.5px;
}
QFrame#HeaderCard, QFrame#KpiCard, QFrame#DetailCard, QFrame#BannerCard, QFrame#ErrorBanner, QFrame#NavRail, QFrame#ModuleCard {
    background-color: #11141B;
    border: 1px solid #2B3242;
    border-radius: 10px;
}
QFrame#BannerCard, QFrame#ErrorBanner {
    border-left: 4px solid #D11F2C;
}
QFrame#ErrorBanner {
    background-color: #1A1216;
}
QFrame#NavRail {
    border-radius: 0px;
    border: none;
    border-right: 1px solid #2B3242;
}
QLabel#Eyebrow {
    color: #E02432;
    font-size: 10.5px;
    font-weight: 800;
    letter-spacing: 1.2px;
}
QLabel#Title {
    color: #F8FAFC;
    font-size: 18px;
    font-weight: 800;
}
QLabel#Sub {
    color: #94A0B4;
    font-size: 11.5px;
}
QLabel#KpiLabel {
    color: #94A0B4;
    font-size: 11px;
    font-weight: 700;
}
QLabel#KpiValue {
    color: #F8FAFC;
    font-size: 22px;
    font-weight: 800;
}
QLabel#GateValue {
    color: #F8FAFC;
    font-size: 26px;
    font-weight: 800;
}
QPushButton {
    background-color: #262C3A;
    color: #F1F5F9;
    border: 1px solid #3B4354;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 700;
}
QPushButton:hover {
    background-color: #323A4C;
}
QPushButton:focus {
    border: 1px solid #D11F2C;
}
QPushButton:disabled,
QPushButton#PrimaryBtn:disabled,
QPushButton#NavBtn:disabled {
    background-color: #1A1F2B;
    color: #7C889B;
    border: 1px solid #2A3142;
}
QPushButton#PrimaryBtn {
    background-color: #C82330;
    color: #FFFFFF;
    border: 1px solid #DC2626;
}
QPushButton#PrimaryBtn:hover {
    background-color: #DF2938;
}
QPushButton#PlanBtn {
    background-color: #1D222D;
    color: #F8FAFC;
    border: 1px solid #D11F2C;
}
QPushButton#PlanBtn:hover {
    background-color: #2A1A20;
}
QPushButton#NavBtn {
    text-align: left;
    padding: 10px 12px;
    background-color: transparent;
    border: 1px solid transparent;
    color: #A4ACB8;
}
QPushButton#NavBtn:hover {
    background-color: #1D222D;
    color: #F8FAFC;
}
QPushButton#NavBtn[active="true"] {
    background-color: #1D222D;
    color: #F8FAFC;
    border: 1px solid #2B3242;
    border-left: 3px solid #D11F2C;
}
QTableWidget {
    background-color: #0E1117;
    alternate-background-color: #131720;
    gridline-color: #222836;
    border: 1px solid #2B3242;
    border-radius: 6px;
    selection-background-color: #2C1B21;
    selection-color: #FFFFFF;
}
QHeaderView::section {
    background-color: #1B202B;
    color: #CBD5E1;
    border: none;
    border-bottom: 1px solid #2B3242;
    padding: 7px 8px;
    font-weight: 700;
    font-size: 11.5px;
}
QLineEdit, QComboBox {
    background-color: #0E1117;
    color: #F1F5F9;
    border: 1px solid #323A4C;
    border-radius: 6px;
    padding: 6px 10px;
}
QPlainTextEdit {
    background-color: #0B0E14;
    color: #CBD5E1;
    border: 1px solid #2B3242;
    border-radius: 6px;
    font-family: 'JetBrains Mono', 'Noto Sans Mono', monospace;
    font-size: 11.5px;
}
QPlainTextEdit#DetailPane, QPlainTextEdit#PlanPane {
    font-family: 'Noto Sans', sans-serif;
    font-size: 12.5px;
    color: #ECEAE4;
    padding: 8px;
}
QScrollArea {
    background-color: transparent;
    border: none;
}
QSplitter::handle {
    background-color: #2B3242;
}
"""


def severity_color(sev: str) -> QColor:
    return {
        "CRITICAL": QColor("#F87171"),
        "HIGH": QColor("#FB923C"),
        "MEDIUM": QColor("#FACC15"),
        "LOW": QColor("#60A5FA"),
        "INFO": QColor("#94A3B8"),
    }.get(sev, QColor("#E2E8F0"))


def status_color(status: str) -> QColor:
    return {
        "PASS": QColor("#34D399"),
        "WARN": QColor("#FBBF24"),
        "FAIL": QColor("#F87171"),
        "BLOQUEADO": QColor("#F87171"),
        "ATENCAO": QColor("#FBBF24"),
        "PARCIAL": QColor("#FB923C"),
        "LIMPO": QColor("#34D399"),
    }.get(status, QColor("#E2E8F0"))


def logo_path() -> Path | None:
    if LOGO_SVG.is_file():
        return LOGO_SVG
    if LOGO_PNG.is_file():
        return LOGO_PNG
    return None
