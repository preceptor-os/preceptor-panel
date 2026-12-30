"""Main panel window: Overview / Security / Performance / Drivers."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from preceptor_panel.adapters.cve import adapt_cve
from preceptor_panel.adapters.drivers import adapt_drivers
from preceptor_panel.adapters.perf import adapt_perf
from preceptor_panel.confirm import gated_mutate_argv
from preceptor_panel.contracts import (
    TIMEOUTS,
    cve_scan_argv,
    drivers_apply_argv,
    drivers_lookup_argv,
    drivers_plan_argv,
    drivers_scan_argv,
    perf_apply_argv,
    perf_revert_argv,
    perf_scan_argv,
    security_center_argv,
)
from preceptor_panel.decode import parse_drivers_apply, parse_single_object
from preceptor_panel.i18n import t
from preceptor_panel.model import ModuleSnapshot, PanelFinding, SchemaError
from preceptor_panel.normalize import aggregate_gate, count_status, overview_findings, sort_findings
from preceptor_panel.resolve import resolve_all_engines, resolve_security_center
from preceptor_panel.runner import RunResult, launch_detached
from preceptor_panel.theme import logo_path, severity_color, status_color
from preceptor_panel.workers import ArgvWorker

NAV_ORDER = ("overview", "security", "performance", "drivers")
MODULE_KEYS = ("security", "performance", "drivers")


def _tabular(label: QLabel) -> None:
    font = label.font()
    font.setFeature(QFont.Tag("tnum"), 1)
    label.setFont(font)


def _kpi_card(title: str) -> tuple[QFrame, QLabel, QLabel]:
    card = QFrame()
    card.setObjectName("KpiCard")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(10, 6, 10, 6)
    layout.setSpacing(1)
    caption = QLabel(title)
    caption.setObjectName("KpiLabel")
    value = QLabel("—")
    value.setObjectName("KpiValue")
    _tabular(value)
    layout.addWidget(caption)
    layout.addWidget(value)
    return card, caption, value


TABLE_MIN_HEIGHT = 220
ROW_HEIGHT = 28
ROW_MIN_HEIGHT = 24


class FindingTable(QWidget):
    def __init__(self, show_module: bool, parent: QWidget | None = None):
        super().__init__(parent)
        self.show_module = show_module
        self.rows: list[PanelFinding] = []
        self.filtered: list[PanelFinding] = []
        expanding = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setSizePolicy(expanding)
        self.setMinimumHeight(TABLE_MIN_HEIGHT + 40)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        filters = QHBoxLayout()
        self.filter_label = QLabel()
        self.status_combo = QComboBox()
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        filters.addWidget(self.filter_label)
        filters.addWidget(self.status_combo)
        filters.addWidget(self.search, 1)
        layout.addLayout(filters)

        self.splitter = QSplitter(Qt.Orientation.Vertical)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setSizePolicy(expanding)
        self.table = QTableWidget(0, 7 if show_module else 6)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.table.setSizePolicy(expanding)
        self.table.setMinimumHeight(TABLE_MIN_HEIGHT)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(ROW_HEIGHT)
        self.table.verticalHeader().setMinimumSectionSize(ROW_MIN_HEIGHT)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setMinimumHeight(64)
        self.detail.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.splitter.addWidget(self.table)
        self.splitter.addWidget(self.detail)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([480, 140])
        layout.addWidget(self.splitter, 1)

        self.status_combo.currentIndexChanged.connect(self._refilter)
        self.search.textChanged.connect(self._refilter)
        self.table.itemSelectionChanged.connect(self._show_detail)

    def _normalize_row_heights(self) -> None:
        self.table.resizeRowsToContents()
        for row in range(self.table.rowCount()):
            height = self.table.rowHeight(row)
            if height < ROW_MIN_HEIGHT or height > 32:
                self.table.setRowHeight(row, ROW_HEIGHT)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.splitter.setSizes([480, 140])
        if self.table.height() < TABLE_MIN_HEIGHT:
            self.table.setMinimumHeight(TABLE_MIN_HEIGHT)

    def set_headers(self, locale: str) -> None:
        self.filter_label.setText(t(locale, "filter_status"))
        current = self.status_combo.currentData()
        self.status_combo.blockSignals(True)
        self.status_combo.clear()
        self.status_combo.addItem(t(locale, "filter_all"), "")
        for status in ("FAIL", "WARN", "PASS"):
            self.status_combo.addItem(status, status)
        idx = max(0, self.status_combo.findData(current or ""))
        self.status_combo.setCurrentIndex(idx)
        self.status_combo.blockSignals(False)
        self.search.setPlaceholderText(t(locale, "search_ph"))
        headers = []
        if self.show_module:
            headers.append(t(locale, "col_module"))
        headers.extend(
            [
                t(locale, "col_status"),
                t(locale, "col_severity"),
                t(locale, "col_id"),
                t(locale, "col_title"),
                t(locale, "col_detail"),
                t(locale, "col_reco"),
            ]
        )
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        if not self.filtered:
            self.detail.setPlainText(t(locale, "detail_ph"))

    def set_rows(self, rows: list[PanelFinding], locale: str) -> None:
        self.rows = list(rows)
        self.locale = locale
        self._refilter()

    def _refilter(self) -> None:
        locale = getattr(self, "locale", "en")
        wanted = self.status_combo.currentData() or ""
        needle = self.search.text().strip().lower()
        filtered: list[PanelFinding] = []
        for row in self.rows:
            if wanted and row.status != wanted:
                continue
            blob = " ".join(
                [row.module, row.id, row.status, row.severity, row.title, row.detail, row.recommendation]
            ).lower()
            if needle and needle not in blob:
                continue
            filtered.append(row)
        self.filtered = filtered
        self.table.setRowCount(len(filtered))
        bold = QFont()
        bold.setBold(True)
        for r, item in enumerate(filtered):
            values: list[str] = []
            if self.show_module:
                values.append(item.module)
            values.extend(
                [item.status, item.severity, item.id, item.title, item.detail, item.recommendation]
            )
            for c, text in enumerate(values):
                cell = QTableWidgetItem(text)
                cell.setToolTip(text)
                status_col = 1 if self.show_module else 0
                sev_col = 2 if self.show_module else 1
                if c == status_col:
                    cell.setForeground(status_color(item.status))
                    cell.setFont(bold)
                if c == sev_col:
                    cell.setForeground(severity_color(item.severity))
                self.table.setItem(r, c, cell)
        self._normalize_row_heights()
        if filtered:
            self.table.selectRow(0)
        else:
            self.detail.setPlainText(t(locale, "no_match") if self.rows else t(locale, "detail_ph"))

    def _show_detail(self) -> None:
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            return
        row = indexes[0].row()
        if row < 0 or row >= len(self.filtered):
            return
        item = self.filtered[row]
        self.detail.setPlainText(
            f"module: {item.module}\n"
            f"id: {item.id}\n"
            f"status: {item.status}    severity: {item.severity}\n"
            f"title: {item.title}\n"
            f"detail: {item.detail}\n"
            f"recommendation: {item.recommendation}"
        )


class PanelWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.locale = "en"
        self.setWindowTitle(t(self.locale, "window_title"))
        self.resize(1280, 800)
        self.setMinimumSize(960, 640)
        icon = logo_path()
        if icon is not None:
            self.setWindowIcon(QIcon(str(icon)))

        launcher = Path(__file__).resolve().parent.parent / "preceptor-panel"
        self.engines = resolve_all_engines(launcher)
        self.security_center = resolve_security_center(launcher)
        self.snapshots: dict[str, ModuleSnapshot | None] = {key: None for key in MODULE_KEYS}
        self.module_errors: dict[str, str | None] = {key: None for key in MODULE_KEYS}
        self.workers: dict[str, ArgvWorker] = {}
        self.inflight: set[str] = set()
        self.pending_all = 0
        self.nav_buttons: dict[str, QPushButton] = {}
        self.current_nav = "overview"

        self._build_ui()
        self._apply_locale()
        self._refresh_overview()
        QShortcut(QKeySequence("F5"), self, activated=self._scan_current)
        QShortcut(QKeySequence("Ctrl+L"), self, activated=self._toggle_locale)
        self.scan_all()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        shell = QHBoxLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        rail = QFrame()
        rail.setObjectName("NavRail")
        rail.setFixedWidth(196)
        rail_layout = QVBoxLayout(rail)
        rail_layout.setContentsMargins(12, 16, 12, 16)
        rail_layout.setSpacing(6)
        self.logo_label = QLabel()
        self.logo_label.setFixedHeight(48)
        icon = logo_path()
        if icon is not None:
            pix = QIcon(str(icon)).pixmap(40, 40)
            self.logo_label.setPixmap(pix)
        rail_layout.addWidget(self.logo_label)
        self.rail_brand = QLabel("PRECEPTOR")
        self.rail_brand.setObjectName("Eyebrow")
        rail_layout.addWidget(self.rail_brand)
        for nav_id in NAV_ORDER:
            btn = QPushButton()
            btn.setObjectName("NavBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, nid=nav_id: self.show_section(nid))
            self.nav_buttons[nav_id] = btn
            rail_layout.addWidget(btn)
        rail_layout.addStretch(1)
        self.locale_btn = QPushButton()
        self.locale_btn.clicked.connect(self._toggle_locale)
        rail_layout.addWidget(self.locale_btn)
        shell.addWidget(rail)

        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(16, 10, 16, 8)
        body_layout.setSpacing(8)

        header = QFrame()
        header.setObjectName("HeaderCard")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 8, 12, 8)
        titles = QVBoxLayout()
        self.eyebrow = QLabel()
        self.eyebrow.setObjectName("Eyebrow")
        self.title = QLabel()
        self.title.setObjectName("Title")
        self.subtitle = QLabel()
        self.subtitle.setObjectName("Sub")
        self.subtitle.setWordWrap(True)
        titles.addWidget(self.eyebrow)
        titles.addWidget(self.title)
        titles.addWidget(self.subtitle)
        header_layout.addLayout(titles, 1)
        self.scan_all_btn = QPushButton()
        self.scan_all_btn.setObjectName("PrimaryBtn")
        self.scan_all_btn.clicked.connect(self.scan_all)
        header_layout.addWidget(self.scan_all_btn, 0, Qt.AlignmentFlag.AlignTop)
        body_layout.addWidget(header)

        self.stack = QStackedWidget()
        expanding = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.stack.setSizePolicy(expanding)
        self.pages = {
            "overview": self._build_overview_page(),
            "security": self._build_security_page(),
            "performance": self._build_performance_page(),
            "drivers": self._build_drivers_page(),
        }
        for nav_id in NAV_ORDER:
            self.pages[nav_id].setSizePolicy(expanding)
            self.stack.addWidget(self.pages[nav_id])
        body_layout.addWidget(self.stack, 1)

        self.status_line = QLabel()
        self.status_line.setObjectName("Sub")
        body_layout.addWidget(self.status_line)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(64)
        body_layout.addWidget(self.log)
        shell.addWidget(body, 1)
        self.show_section("overview")

    def _build_overview_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        gate_row = QHBoxLayout()
        self.ov_gate_card, self.ov_gate_caption, self.ov_gate_value = _kpi_card("GATE")
        self.ov_gate_value.setObjectName("GateValue")
        _tabular(self.ov_gate_value)
        self.ov_fail_card, self.ov_fail_caption, self.ov_fail_value = _kpi_card("FAIL")
        self.ov_warn_card, self.ov_warn_caption, self.ov_warn_value = _kpi_card("WARN")
        self.ov_pass_card, self.ov_pass_caption, self.ov_pass_value = _kpi_card("PASS")
        for card in (self.ov_gate_card, self.ov_fail_card, self.ov_warn_card, self.ov_pass_card):
            gate_row.addWidget(card)
        layout.addLayout(gate_row)

        modules = QHBoxLayout()
        self.module_cards: dict[str, dict[str, Any]] = {}
        for key in MODULE_KEYS:
            card = QFrame()
            card.setObjectName("ModuleCard")
            card_layout = QHBoxLayout(card)
            card_layout.setContentsMargins(10, 8, 10, 8)
            text_col = QVBoxLayout()
            text_col.setSpacing(2)
            name = QLabel()
            name.setObjectName("KpiLabel")
            gate = QLabel("—")
            gate.setObjectName("KpiValue")
            _tabular(gate)
            meta = QLabel("—")
            meta.setObjectName("Sub")
            meta.setWordWrap(True)
            jump = QPushButton()
            jump.clicked.connect(lambda _c=False, nid=key: self.show_section(nid))
            text_col.addWidget(name)
            text_col.addWidget(gate)
            text_col.addWidget(meta)
            card_layout.addLayout(text_col, 1)
            card_layout.addWidget(jump, 0, Qt.AlignmentFlag.AlignVCenter)
            modules.addWidget(card)
            self.module_cards[key] = {"name": name, "gate": gate, "meta": meta, "jump": jump}
        layout.addLayout(modules)

        self.ov_table_label = QLabel()
        self.ov_table_label.setObjectName("Sub")
        layout.addWidget(self.ov_table_label)
        self.ov_table = FindingTable(show_module=True)
        self.ov_table.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        layout.addWidget(self.ov_table, 1)
        return page

    def _module_toolbar(self, scan_slot: Callable[[], None]) -> tuple[QHBoxLayout, QPushButton]:
        bar = QHBoxLayout()
        scan_btn = QPushButton()
        scan_btn.setObjectName("PrimaryBtn")
        scan_btn.clicked.connect(scan_slot)
        bar.addWidget(scan_btn)
        bar.addStretch(1)
        return bar, scan_btn

    def _build_security_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        bar, self.sec_scan_btn = self._module_toolbar(self.scan_security)
        self.sec_open_btn = QPushButton()
        self.sec_open_btn.clicked.connect(self.open_security_center)
        bar.addWidget(self.sec_open_btn)
        layout.addLayout(bar)

        kpis = QHBoxLayout()
        self.sec_gate_card, self.sec_gate_caption, self.sec_gate_value = _kpi_card("GATE")
        self.sec_crit_card, self.sec_crit_caption, self.sec_crit_value = _kpi_card("CRITICAL")
        self.sec_kev_card, self.sec_kev_caption, self.sec_kev_value = _kpi_card("KEV")
        self.sec_fail_card, self.sec_fail_caption, self.sec_fail_value = _kpi_card("FAIL")
        for card in (self.sec_gate_card, self.sec_crit_card, self.sec_kev_card, self.sec_fail_card):
            kpis.addWidget(card)
        layout.addLayout(kpis)

        banner = QFrame()
        banner.setObjectName("BannerCard")
        banner_layout = QVBoxLayout(banner)
        banner_layout.setContentsMargins(12, 8, 12, 8)
        self.sec_banner = QLabel()
        self.sec_banner.setWordWrap(True)
        banner_layout.addWidget(self.sec_banner)
        layout.addWidget(banner)

        self.sec_table_label = QLabel()
        self.sec_table_label.setObjectName("Sub")
        layout.addWidget(self.sec_table_label)
        self.sec_table = FindingTable(show_module=False)
        self.sec_table.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        layout.addWidget(self.sec_table, 1)
        self.sec_plan_label = QLabel()
        self.sec_plan_label.setObjectName("KpiLabel")
        layout.addWidget(self.sec_plan_label)
        self.sec_plan = QPlainTextEdit()
        self.sec_plan.setReadOnly(True)
        self.sec_plan.setMaximumHeight(140)
        layout.addWidget(self.sec_plan)
        return page

    def _build_performance_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        bar, self.perf_scan_btn = self._module_toolbar(self.scan_performance)
        self.perf_apply_btn = QPushButton()
        self.perf_apply_btn.setObjectName("PrimaryBtn")
        self.perf_apply_btn.clicked.connect(self.confirm_perf_apply)
        self.perf_revert_btn = QPushButton()
        self.perf_revert_btn.clicked.connect(self.confirm_perf_revert)
        bar.addWidget(self.perf_apply_btn)
        bar.addWidget(self.perf_revert_btn)
        layout.addLayout(bar)

        kpis = QHBoxLayout()
        self.perf_gate_card, self.perf_gate_caption, self.perf_gate_value = _kpi_card("GATE")
        self.perf_fail_card, self.perf_fail_caption, self.perf_fail_value = _kpi_card("FAIL")
        self.perf_warn_card, self.perf_warn_caption, self.perf_warn_value = _kpi_card("WARN")
        self.perf_pass_card, self.perf_pass_caption, self.perf_pass_value = _kpi_card("PASS")
        for card in (self.perf_gate_card, self.perf_fail_card, self.perf_warn_card, self.perf_pass_card):
            kpis.addWidget(card)
        layout.addLayout(kpis)

        self.perf_table_label = QLabel()
        self.perf_table_label.setObjectName("Sub")
        layout.addWidget(self.perf_table_label)
        self.perf_table = FindingTable(show_module=False)
        self.perf_table.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        layout.addWidget(self.perf_table, 1)
        self.perf_plan_label = QLabel()
        self.perf_plan_label.setObjectName("KpiLabel")
        layout.addWidget(self.perf_plan_label)
        self.perf_plan = QPlainTextEdit()
        self.perf_plan.setReadOnly(True)
        self.perf_plan.setMaximumHeight(140)
        layout.addWidget(self.perf_plan)
        return page

    def _build_drivers_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        bar, self.drv_scan_btn = self._module_toolbar(self.scan_drivers)
        self.drv_lookup_btn = QPushButton()
        self.drv_lookup_btn.clicked.connect(self.lookup_drivers)
        self.drv_plan_btn = QPushButton()
        self.drv_plan_btn.clicked.connect(self.plan_drivers)
        self.drv_apply_btn = QPushButton()
        self.drv_apply_btn.setObjectName("PrimaryBtn")
        self.drv_apply_btn.clicked.connect(self.confirm_drivers_apply)
        bar.addWidget(self.drv_lookup_btn)
        bar.addWidget(self.drv_plan_btn)
        bar.addWidget(self.drv_apply_btn)
        layout.addLayout(bar)

        kpis = QHBoxLayout()
        self.drv_gate_card, self.drv_gate_caption, self.drv_gate_value = _kpi_card("GATE")
        self.drv_fail_card, self.drv_fail_caption, self.drv_fail_value = _kpi_card("FAIL")
        self.drv_warn_card, self.drv_warn_caption, self.drv_warn_value = _kpi_card("WARN")
        self.drv_pass_card, self.drv_pass_caption, self.drv_pass_value = _kpi_card("PASS")
        for card in (self.drv_gate_card, self.drv_fail_card, self.drv_warn_card, self.drv_pass_card):
            kpis.addWidget(card)
        layout.addLayout(kpis)

        self.drv_note = QLabel()
        self.drv_note.setObjectName("Sub")
        layout.addWidget(self.drv_note)
        self.drv_table_label = QLabel()
        self.drv_table_label.setObjectName("Sub")
        layout.addWidget(self.drv_table_label)
        self.drv_table = FindingTable(show_module=False)
        self.drv_table.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        layout.addWidget(self.drv_table, 1)
        self.drv_plan_label = QLabel()
        self.drv_plan_label.setObjectName("KpiLabel")
        layout.addWidget(self.drv_plan_label)
        self.drv_plan = QPlainTextEdit()
        self.drv_plan.setReadOnly(True)
        self.drv_plan.setMaximumHeight(140)
        layout.addWidget(self.drv_plan)
        return page

    def _apply_locale(self) -> None:
        loc = self.locale
        self.setWindowTitle(t(loc, "window_title"))
        self.eyebrow.setText(t(loc, "eyebrow"))
        self.title.setText(t(loc, "title"))
        self.subtitle.setText(t(loc, "subtitle"))
        self.scan_all_btn.setText(t(loc, "scan_all"))
        self.locale_btn.setText(t(loc, "locale_btn"))
        self.nav_buttons["overview"].setText(t(loc, "nav_overview"))
        self.nav_buttons["security"].setText(t(loc, "nav_security"))
        self.nav_buttons["performance"].setText(t(loc, "nav_performance"))
        self.nav_buttons["drivers"].setText(t(loc, "nav_drivers"))
        self.log.setPlaceholderText(t(loc, "log_ph"))

        self.ov_gate_caption.setText(t(loc, "kpi_gate"))
        self.ov_fail_caption.setText(t(loc, "kpi_fail"))
        self.ov_warn_caption.setText(t(loc, "kpi_warn"))
        self.ov_pass_caption.setText(t(loc, "kpi_pass"))
        self.ov_table_label.setText(t(loc, "overview_table"))
        self.ov_table.locale = loc
        self.ov_table.set_headers(loc)
        for key, label_key in (
            ("security", "module_security"),
            ("performance", "module_performance"),
            ("drivers", "module_drivers"),
        ):
            self.module_cards[key]["name"].setText(t(loc, label_key))
            self.module_cards[key]["jump"].setText(t(loc, "jump"))

        self.sec_scan_btn.setText(t(loc, "scan"))
        self.sec_open_btn.setText(t(loc, "open_security_center"))
        self.sec_gate_caption.setText(t(loc, "kpi_gate"))
        self.sec_crit_caption.setText(t(loc, "kpi_critical"))
        self.sec_kev_caption.setText(t(loc, "kpi_kev"))
        self.sec_fail_caption.setText(t(loc, "kpi_fail"))
        self.sec_banner.setText(t(loc, "security_handoff"))
        self.sec_table_label.setText(t(loc, "security_table"))
        self.sec_plan_label.setText(t(loc, "update_plan"))
        self.sec_table.locale = loc
        self.sec_table.set_headers(loc)

        self.perf_scan_btn.setText(t(loc, "scan"))
        self.perf_apply_btn.setText(t(loc, "apply"))
        self.perf_revert_btn.setText(t(loc, "revert"))
        self.perf_gate_caption.setText(t(loc, "kpi_gate"))
        self.perf_fail_caption.setText(t(loc, "kpi_fail"))
        self.perf_warn_caption.setText(t(loc, "kpi_warn"))
        self.perf_pass_caption.setText(t(loc, "kpi_pass"))
        self.perf_table_label.setText(t(loc, "perf_table"))
        self.perf_plan_label.setText(t(loc, "perf_plan"))
        self.perf_table.locale = loc
        self.perf_table.set_headers(loc)

        self.drv_scan_btn.setText(t(loc, "scan"))
        self.drv_lookup_btn.setText(t(loc, "lookup"))
        self.drv_plan_btn.setText(t(loc, "plan"))
        self.drv_apply_btn.setText(t(loc, "apply"))
        self.drv_gate_caption.setText(t(loc, "kpi_gate"))
        self.drv_fail_caption.setText(t(loc, "kpi_fail"))
        self.drv_warn_caption.setText(t(loc, "kpi_warn"))
        self.drv_pass_caption.setText(t(loc, "kpi_pass"))
        self.drv_note.setText(t(loc, "offline_note"))
        self.drv_table_label.setText(t(loc, "drivers_table"))
        self.drv_plan_label.setText(t(loc, "drivers_plan"))
        self.drv_table.locale = loc
        self.drv_table.set_headers(loc)
        self._refresh_all_views()

    def _toggle_locale(self) -> None:
        self.locale = "pt" if self.locale == "en" else "en"
        self._apply_locale()

    def show_section(self, nav_id: str) -> None:
        if nav_id not in self.pages:
            return
        self.current_nav = nav_id
        self.stack.setCurrentWidget(self.pages[nav_id])
        for key, btn in self.nav_buttons.items():
            btn.setProperty("active", "true" if key == nav_id else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if nav_id in MODULE_KEYS and self.snapshots.get(nav_id) is None and not self._busy():
            self._scan_module(nav_id)

    def _busy(self) -> bool:
        if self.inflight:
            return True
        return any(worker.isRunning() for worker in self.workers.values())

    def _set_busy_ui(self) -> None:
        busy = self._busy()
        self.scan_all_btn.setEnabled(not busy)
        self.sec_scan_btn.setEnabled(not busy)
        self.perf_scan_btn.setEnabled(not busy)
        self.drv_scan_btn.setEnabled(not busy)
        self.drv_lookup_btn.setEnabled(not busy)
        self.drv_plan_btn.setEnabled(not busy)
        self._sync_apply_buttons()

    def _sync_apply_buttons(self) -> None:
        busy = self._busy()
        perf = self.snapshots.get("performance")
        perf_ok = bool(perf and perf.ok and self.engines.get("perf"))
        helper_fail = bool(perf and perf.kpis.get("helper_fail"))
        self.perf_apply_btn.setEnabled(perf_ok and not helper_fail and not busy)
        self.perf_revert_btn.setEnabled(bool(self.engines.get("perf")) and not busy and perf_ok)
        if helper_fail:
            self.perf_apply_btn.setToolTip(t(self.locale, "apply_blocked_helper"))
        elif not perf_ok:
            self.perf_apply_btn.setToolTip(t(self.locale, "apply_need_scan"))
        else:
            self.perf_apply_btn.setToolTip(t(self.locale, "apply"))
        drv = self.snapshots.get("drivers")
        drv_ok = bool(drv and drv.ok and self.engines.get("drivers"))
        self.drv_apply_btn.setEnabled(drv_ok and not busy)
        self.sec_open_btn.setEnabled(True)

    def _append_log(self, line: str) -> None:
        self.log.appendPlainText(line)

    def _scan_current(self) -> None:
        if self.current_nav == "overview":
            self.scan_all()
        elif self.current_nav == "security":
            self.scan_security()
        elif self.current_nav == "performance":
            self.scan_performance()
        elif self.current_nav == "drivers":
            self.scan_drivers()

    def scan_all(self) -> None:
        if self._busy():
            self.status_line.setText(t(self.locale, "busy"))
            return
        self.pending_all = 0
        self.status_line.setText(t(self.locale, "scanning_all"))
        for module in MODULE_KEYS:
            started = self._scan_module(module, from_all=True)
            if started:
                self.pending_all += 1
        if self.pending_all == 0:
            self._refresh_overview()
            self._set_busy_ui()

    def scan_security(self) -> None:
        self._scan_module("security")

    def scan_performance(self) -> None:
        self._scan_module("performance")

    def scan_drivers(self) -> None:
        self._scan_module("drivers")

    def lookup_drivers(self) -> None:
        self._run_drivers_read("lookup")

    def plan_drivers(self) -> None:
        self._run_drivers_read("plan")

    def _engine_for(self, module: str) -> str | None:
        mapping = {"security": "cve", "performance": "perf", "drivers": "drivers"}
        return self.engines.get(mapping[module])

    def _scan_argv(self, module: str, engine: str) -> tuple[list[str], int]:
        if module == "security":
            return cve_scan_argv(engine), TIMEOUTS["cve_scan"]
        if module == "performance":
            return perf_scan_argv(engine), TIMEOUTS["perf_scan"]
        return drivers_scan_argv(engine), TIMEOUTS["drivers_scan"]

    def _scan_module(self, module: str, from_all: bool = False) -> bool:
        if module in self.inflight:
            return False
        if self.workers.get(module) is not None and self.workers[module].isRunning():
            return False
        engine = self._engine_for(module)
        if not engine:
            self.module_errors[module] = t(self.locale, "engine_missing")
            self.snapshots[module] = ModuleSnapshot(
                module=module,
                schema_ok=False,
                gate="PARCIAL",
                error=t(self.locale, "engine_missing"),
            )
            self._append_log(f"{module}: {t(self.locale, 'engine_missing')}")
            self._refresh_all_views()
            return False
        argv, timeout_s = self._scan_argv(module, engine)
        if not from_all:
            self.status_line.setText(t(self.locale, "scanning", module=module))
        worker = ArgvWorker(argv, timeout_s, self)
        worker.finished_run.connect(lambda result, mod=module: self._on_scan_done(mod, result))
        self.workers[module] = worker
        self.inflight.add(module)
        worker.start()
        self._set_busy_ui()
        return True

    def _run_drivers_read(self, kind: str) -> None:
        if self._busy():
            self.status_line.setText(t(self.locale, "busy"))
            return
        engine = self.engines.get("drivers")
        if not engine:
            self._append_log(t(self.locale, "engine_missing"))
            return
        if kind == "lookup":
            argv, timeout_s = drivers_lookup_argv(engine), TIMEOUTS["drivers_lookup"]
        else:
            argv, timeout_s = drivers_plan_argv(engine), TIMEOUTS["drivers_plan"]
        worker = ArgvWorker(argv, timeout_s, self)
        worker.finished_run.connect(lambda result, k=kind: self._on_drivers_read_done(k, result))
        self.workers["drivers"] = worker
        self.inflight.add("drivers")
        worker.start()
        self._set_busy_ui()

    def _parse_scan(self, module: str, result: RunResult) -> ModuleSnapshot:
        if result.timed_out:
            timeout_key = {
                "security": TIMEOUTS["cve_scan"],
                "performance": TIMEOUTS["perf_scan"],
                "drivers": TIMEOUTS["drivers_scan"],
            }[module]
            raise ValueError(t(self.locale, "timeout", sec=timeout_key))
        if result.os_error:
            raise ValueError(result.os_error)
        stdout = result.stdout or ""
        try:
            data = parse_single_object(stdout)
        except ValueError as exc:
            if result.returncode != 0:
                err = (result.stderr or stdout or f"exit {result.returncode}").strip()
                raise ValueError(err) from exc
            raise ValueError(t(self.locale, "json_error", err=str(exc))) from exc
        try:
            if module == "security":
                snap = adapt_cve(data)
            elif module == "performance":
                snap = adapt_perf(data, scan=True)
            else:
                snap = adapt_drivers(data)
        except SchemaError as exc:
            raise ValueError(t(self.locale, "schema_refuse", err=str(exc))) from exc
        snap.engine_path = self._engine_for(module)
        return snap

    def _on_scan_done(self, module: str, result: RunResult) -> None:
        self.inflight.discard(module)
        try:
            snap = self._parse_scan(module, result)
            self.snapshots[module] = snap
            self.module_errors[module] = None
            self.status_line.setText(
                t(self.locale, "scan_ok", gate=snap.gate, n=len(snap.findings))
            )
        except ValueError as exc:
            self.snapshots[module] = ModuleSnapshot(
                module=module,
                schema_ok=False,
                gate="PARCIAL",
                error=str(exc),
                engine_path=self._engine_for(module),
            )
            self.module_errors[module] = str(exc)
            self._append_log(f"{module}: {exc}")
            self.status_line.setText(str(exc))
        if self.pending_all:
            self.pending_all -= 1
        self._refresh_all_views()
        self._set_busy_ui()

    def _on_drivers_read_done(self, kind: str, result: RunResult) -> None:
        self.inflight.discard("drivers")
        try:
            if result.timed_out:
                raise ValueError(t(self.locale, "timeout", sec=TIMEOUTS["drivers_plan"]))
            if result.os_error:
                raise ValueError(result.os_error)
            data = parse_single_object(result.stdout)
            snap = adapt_drivers(data)
            snap.engine_path = self.engines.get("drivers")
            self.snapshots["drivers"] = snap
            self.module_errors["drivers"] = None
            self._render_drivers_plan(data)
            self.status_line.setText(
                t(self.locale, "scan_ok", gate=snap.gate, n=len(snap.findings))
            )
        except (ValueError, SchemaError) as exc:
            self._append_log(f"drivers {kind}: {exc}")
            self.status_line.setText(str(exc))
        self._refresh_all_views()
        self._set_busy_ui()

    def _refresh_all_views(self) -> None:
        self._refresh_overview()
        self._refresh_security()
        self._refresh_performance()
        self._refresh_drivers()
        self._sync_apply_buttons()

    def _refresh_overview(self) -> None:
        loc = self.locale
        gate = aggregate_gate(self.snapshots)
        rows = overview_findings(self.snapshots)
        self.ov_gate_value.setText(gate)
        self.ov_gate_value.setStyleSheet(f"color: {status_color(gate).name()}; font-size: 26px; font-weight: 800;")
        self.ov_fail_value.setText(str(count_status(rows, "FAIL")))
        self.ov_warn_value.setText(str(count_status(rows, "WARN")))
        self.ov_pass_value.setText(str(count_status(rows, "PASS")))
        self.ov_table.set_rows(rows, loc)
        for key in MODULE_KEYS:
            snap = self.snapshots.get(key)
            card = self.module_cards[key]
            if snap is None:
                card["gate"].setText(t(loc, "kpi_wait"))
                card["meta"].setText(t(loc, "kpi_wait"))
                continue
            if not snap.ok:
                card["gate"].setText("PARCIAL")
                card["meta"].setText(snap.error or t(loc, "engine_missing"))
                continue
            card["gate"].setText(snap.gate)
            card["gate"].setStyleSheet(
                f"color: {status_color(snap.gate).name()}; font-size: 22px; font-weight: 800;"
            )
            k = snap.kpis
            if key == "security":
                card["meta"].setText(
                    f"CRITICAL {k.get('critical_count', 0)}  ·  KEV {k.get('kev_count', 0)}  ·  "
                    f"findings {k.get('finding_count', 0)}"
                )
            elif key == "performance":
                card["meta"].setText(
                    f"PASS {k.get('pass_count', 0)}  WARN {k.get('warn_count', 0)}  "
                    f"FAIL {k.get('fail_count', 0)}"
                )
            else:
                card["meta"].setText(
                    f"PASS {k.get('pass_count', 0)}  WARN {k.get('warn_count', 0)}  "
                    f"FAIL {k.get('fail_count', 0)}"
                )

    def _refresh_security(self) -> None:
        snap = self.snapshots.get("security")
        loc = self.locale
        if snap is None or not snap.ok:
            self.sec_gate_value.setText("—")
            self.sec_crit_value.setText("—")
            self.sec_kev_value.setText("—")
            self.sec_fail_value.setText("—")
            self.sec_table.set_rows([], loc)
            err = (snap.error if snap else None) or self.module_errors.get("security")
            self.sec_plan.setPlainText(err or t(loc, "plan_empty"))
            return
        k = snap.kpis
        self.sec_gate_value.setText(str(k.get("gate") or snap.gate))
        self.sec_crit_value.setText(str(k.get("critical_count") or 0))
        self.sec_kev_value.setText(str(k.get("kev_count") or 0))
        self.sec_fail_value.setText(str(count_status(snap.findings, "FAIL")))
        self.sec_table.set_rows(sort_findings(snap.findings), loc)
        plan = snap.raw.get("update_plan") if isinstance(snap.raw.get("update_plan"), dict) else {}
        lines = [
            f"helper_installed: {plan.get('helper_installed')}",
            f"full_upgrade_required: {plan.get('full_upgrade_required')}",
            f"reboot_recommended: {plan.get('reboot_recommended')}",
            f"warning_note: {plan.get('warning_note') or ''}",
            "",
        ]
        for step in plan.get("steps") or []:
            lines.append(f"- {step}")
        if plan.get("safe_command"):
            lines.append("")
            lines.append(f"safe_command: {plan.get('safe_command')}")
        self.sec_plan.setPlainText("\n".join(lines) if plan else t(loc, "plan_empty"))

    def _refresh_performance(self) -> None:
        snap = self.snapshots.get("performance")
        loc = self.locale
        if snap is None or not snap.ok:
            self.perf_gate_value.setText("—")
            self.perf_fail_value.setText("—")
            self.perf_warn_value.setText("—")
            self.perf_pass_value.setText("—")
            self.perf_table.set_rows([], loc)
            err = (snap.error if snap else None) or self.module_errors.get("performance")
            self.perf_plan.setPlainText(err or t(loc, "plan_empty"))
            return
        k = snap.kpis
        self.perf_gate_value.setText(str(k.get("gate") or snap.gate))
        self.perf_fail_value.setText(str(k.get("fail_count") or 0))
        self.perf_warn_value.setText(str(k.get("warn_count") or 0))
        self.perf_pass_value.setText(str(k.get("pass_count") or 0))
        self.perf_table.set_rows(sort_findings(snap.findings), loc)
        plan = snap.raw.get("plan") if isinstance(snap.raw.get("plan"), dict) else {}
        lines = [
            f"helper_trusted: {plan.get('helper_trusted')}",
            f"helper_path: {plan.get('helper_path')}",
            f"reboot_required: {plan.get('reboot_required')}",
            f"requires_confirm: {plan.get('requires_confirm')}",
            "",
        ]
        for step in plan.get("steps") or []:
            if isinstance(step, dict):
                lines.append(f"{step.get('order')}. {step.get('id')}: {step.get('detail')}")
        if plan.get("helper_trusted") is False or k.get("helper_fail"):
            lines.append("")
            lines.append(t(loc, "apply_blocked_helper"))
        self.perf_plan.setPlainText("\n".join(lines) if plan else t(loc, "plan_empty"))

    def _refresh_drivers(self) -> None:
        snap = self.snapshots.get("drivers")
        loc = self.locale
        if snap is None or not snap.ok:
            self.drv_gate_value.setText("—")
            self.drv_fail_value.setText("—")
            self.drv_warn_value.setText("—")
            self.drv_pass_value.setText("—")
            self.drv_table.set_rows([], loc)
            err = (snap.error if snap else None) or self.module_errors.get("drivers")
            if not self.drv_plan.toPlainText():
                self.drv_plan.setPlainText(err or t(loc, "plan_empty"))
            return
        k = snap.kpis
        self.drv_gate_value.setText(str(k.get("gate") or snap.gate))
        self.drv_fail_value.setText(str(k.get("fail_count") or 0))
        self.drv_warn_value.setText(str(k.get("warn_count") or 0))
        self.drv_pass_value.setText(str(k.get("pass_count") or 0))
        self.drv_table.set_rows(sort_findings(snap.findings), loc)
        if isinstance(snap.raw.get("plan"), dict):
            self._render_drivers_plan(snap.raw)

    def _render_drivers_plan(self, data: dict[str, Any]) -> None:
        plan = data.get("plan") if isinstance(data.get("plan"), dict) else {}
        if not plan:
            return
        lines = [
            f"full_upgrade_required: {plan.get('full_upgrade_required')}",
            f"pending_upgrades: {plan.get('pending_upgrades')}",
            "",
        ]
        for step in plan.get("steps") or []:
            lines.append(f"- {step}")
        recipes = plan.get("recipes") or []
        if recipes:
            lines.append("")
            lines.append("recipes:")
            for recipe in recipes:
                lines.append(f"- {recipe}")
        self.drv_plan.setPlainText("\n".join(lines))

    def open_security_center(self) -> None:
        binary = self.security_center or resolve_security_center()
        self.security_center = binary
        if not binary:
            QMessageBox.information(
                self,
                t(self.locale, "open_security_center"),
                t(self.locale, "security_center_missing"),
            )
            return
        err = launch_detached(security_center_argv(binary))
        if err:
            self._append_log(err)
            QMessageBox.warning(self, t(self.locale, "open_security_center"), err)

    def _ask_confirm(self, title: str, body: str) -> bool:
        ans = QMessageBox.question(
            self,
            title,
            body,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return ans == QMessageBox.StandardButton.Yes

    def confirm_perf_apply(self) -> None:
        snap = self.snapshots.get("performance")
        engine = self.engines.get("perf")
        if not snap or not snap.ok or not engine:
            QMessageBox.information(self, t(self.locale, "apply"), t(self.locale, "apply_need_scan"))
            return
        if snap.kpis.get("helper_fail"):
            QMessageBox.warning(self, t(self.locale, "apply"), t(self.locale, "apply_blocked_helper"))
            return
        plan = snap.raw.get("plan") if isinstance(snap.raw.get("plan"), dict) else {}
        steps = plan.get("steps") or []
        step_lines = "\n".join(
            f"{step.get('order', i)}. {step.get('id')}: {step.get('detail')}"
            if isinstance(step, dict)
            else str(step)
            for i, step in enumerate(steps, start=1)
        ) or "—"
        argv = perf_apply_argv(engine)
        body = t(
            self.locale,
            "confirm_apply_body",
            trusted=plan.get("helper_trusted"),
            reboot=plan.get("reboot_required"),
            steps=step_lines,
            argv=" ".join(argv),
        )
        mutate_argv = gated_mutate_argv(
            lambda: self._ask_confirm(t(self.locale, "confirm_apply_title"), body),
            argv,
        )
        if mutate_argv is None:
            return
        self._run_mutate("performance", mutate_argv, TIMEOUTS["perf_apply"])

    def confirm_perf_revert(self) -> None:
        engine = self.engines.get("perf")
        snap = self.snapshots.get("performance")
        if not engine or not snap or not snap.ok:
            QMessageBox.information(self, t(self.locale, "revert"), t(self.locale, "apply_need_scan"))
            return
        argv = perf_revert_argv(engine)
        mutate_argv = gated_mutate_argv(
            lambda: self._ask_confirm(
                t(self.locale, "confirm_revert_title"),
                t(self.locale, "confirm_revert_body", argv=" ".join(argv)),
            ),
            argv,
        )
        if mutate_argv is None:
            return
        self._run_mutate("performance", mutate_argv, TIMEOUTS["perf_revert"])

    def confirm_drivers_apply(self) -> None:
        snap = self.snapshots.get("drivers")
        engine = self.engines.get("drivers")
        if not snap or not snap.ok or not engine:
            QMessageBox.information(self, t(self.locale, "apply"), t(self.locale, "apply_need_scan"))
            return
        plan = snap.raw.get("plan") if isinstance(snap.raw.get("plan"), dict) else {}
        steps = plan.get("steps") or []
        step_lines = "\n".join(f"- {step}" for step in steps) or self.drv_plan.toPlainText() or "—"
        argv = drivers_apply_argv(engine)
        mutate_argv = gated_mutate_argv(
            lambda: self._ask_confirm(
                t(self.locale, "confirm_drivers_title"),
                t(self.locale, "confirm_drivers_body", steps=step_lines, argv=" ".join(argv)),
            ),
            argv,
        )
        if mutate_argv is None:
            return
        self._run_mutate("drivers", mutate_argv, TIMEOUTS["drivers_apply"])

    def _run_mutate(self, module: str, argv: list[str], timeout_s: int) -> None:
        if self._busy():
            self.status_line.setText(t(self.locale, "busy"))
            return
        worker = ArgvWorker(argv, timeout_s, self)
        worker.finished_run.connect(lambda result, mod=module: self._on_mutate_done(mod, result))
        self.workers[module] = worker
        self.inflight.add(module)
        worker.start()
        self._set_busy_ui()

    def _on_mutate_done(self, module: str, result: RunResult) -> None:
        self.inflight.discard(module)
        if result.timed_out:
            self._append_log(t(self.locale, "timeout", sec=TIMEOUTS["perf_apply"]))
            self._set_busy_ui()
            return
        if result.os_error:
            self._append_log(result.os_error)
            self._set_busy_ui()
            return
        self._append_log(t(self.locale, "apply_done", code=result.returncode))
        if result.stdout:
            self._append_log(result.stdout.strip()[:4000])
        if result.stderr:
            self._append_log(result.stderr.strip()[:2000])
        if module == "drivers":
            try:
                plan, report = parse_drivers_apply(result.stdout)
                if plan is not None:
                    self._render_drivers_plan(plan)
                apply_block = report.get("apply") if isinstance(report.get("apply"), dict) else {}
                reason = apply_block.get("skipped_reason")
                if reason == "nothing_to_install":
                    self.status_line.setText(t(self.locale, "nothing_to_install"))
                elif result.returncode == 67 or reason == "pending_upgrades":
                    self.status_line.setText(t(self.locale, "pending_upgrades"))
                else:
                    self.status_line.setText(t(self.locale, "apply_done", code=result.returncode))
            except ValueError as exc:
                self._append_log(str(exc))
        self._set_busy_ui()
        if module == "performance":
            self.scan_performance()
        elif module == "drivers":
            self.scan_drivers()
