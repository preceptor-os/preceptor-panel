# Preceptor Panel (`preceptor-panel`)

[![Repository](https://img.shields.io/badge/Preceptor_OS-Host_Panel-D11F2C?style=for-the-badge)](https://github.com/preceptor-os/preceptor-panel)
[![Desktop](https://img.shields.io/badge/PyQt6-Obsidian_Crimson-171A20?style=for-the-badge)](#identity)
[![License: MIT](https://img.shields.io/badge/License-MIT-282C35?style=for-the-badge)](./LICENSE)

Unprivileged PyQt6 window for host findings from `preceptor-cve-center`, `preceptor-perf-center`, and `preceptor-drivers`. Version `0.1.0`.

Portuguese documentation: [README.pt-BR.md](./README.pt-BR.md).

Public target: [https://github.com/preceptor-os/preceptor-panel](https://github.com/preceptor-os/preceptor-panel).

This repository ships the panel only. The engines stay in their own repositories:

| Binary | Role | Repository |
| :--- | :--- | :--- |
| `preceptor-cve-center` | CVE scan with CISA KEV and boot-health checks | [preceptor-cve-center](https://github.com/preceptor-os/preceptor-cve-center) |
| `preceptor-perf-center` | Performance scan and confirmed apply or revert | [preceptor-perf-center](https://github.com/preceptor-os/preceptor-perf-center) |
| `preceptor-drivers` | Offline hardware inventory and confirmed apply | [preceptor-drivers](https://github.com/preceptor-os/preceptor-drivers) |
| `preceptor-security-center` | CVE apply window (sibling of the CVE engine) | [preceptor-cve-center](https://github.com/preceptor-os/preceptor-cve-center) |

The engine CLIs remain the operator interface. The panel execs those binaries with a locked argv list and parses JSON. Engine sources stay in the engine repositories.

---

## Window

Four pages sit on the rail. Overview comes first, then Security, then Performance, then Drivers.

Overview shows the aggregate gate (`LIMPO`, `ATENCAO`, `BLOQUEADO`, or `PARCIAL`) with FAIL/WARN/PASS counts. Each module has a card. The merged table is Finding / Recommendation; Overview also prints Module, and every row keeps Status and Severity.

Security lists CVE findings plus health checks. CRITICAL and KEV counts sit above the Finding / Recommendation table. The CVE update plan is read-only text. Open Security Center starts `preceptor-security-center`.

Performance uses that same Finding / Recommendation table and shows the apply plan. Apply and Revert stay closed until a schema-valid scan exists. Apply also stays closed when helper trust is `FAIL`.

Drivers runs an offline scan. Lookup and Plan are separate buttons. Apply stays closed until a schema-valid scan exists.

Selecting a row fills a formatted detail pane. The pane shows the title, then labeled status, severity, module, id, evidence, and recommendation.

Each section keeps its own header subtitle and a status line under the pages. Overview reports the aggregate gate and finding count. A module page reports that gate and row count, or wait and error text while a scan is pending.

Default locale is Portuguese (PT-BR). The rail button or `Ctrl+L` switches chrome, findings, evidence, recommendations, and plans to English. `F5` rescans the current section. Startup runs Scan all. Scan all sits in the header as a secondary button. Scan on a module page is the primary action.

```mermaid
flowchart LR
    Panel[preceptor-panel]
    CVE[preceptor-cve-center]
    Perf[preceptor-perf-center]
    Drv[preceptor-drivers]
    Sec[preceptor-security-center]
    Panel -->|"scan --json"| CVE
    Panel -->|"scan --json / apply --confirm / revert --confirm"| Perf
    Panel -->|"--offline --json scan lookup plan apply --yes"| Drv
    Panel -->|"detached launch"| Sec
```

---

## Invariants

1. Scans call the engine JSON verbs and do not write host state. Drivers read verbs always pass `--offline`.
2. Performance Apply and Revert, plus Drivers Apply, open a dialog with the plan and the exact argv. After Yes the panel runs `preceptor-perf-center apply --confirm`, `preceptor-perf-center revert --confirm`, or `preceptor-drivers --offline --json apply --yes`. Cancel leaves the host unchanged.
3. The Security section displays the CVE update plan. Full CVE apply is handed off to `preceptor-security-center`.
4. The panel is a PyQt6 process. Engine I/O uses `subprocess` with an argv list. The panel binary does not embed Electron and does not bind a TCP port. It does not invoke `pkexec`. Privileged helpers belong to the engine repositories when an engine needs them.
5. Schema refuse is fail-closed. CVE and Perf reports need `schema_version` `"1.0.0"`. A Perf scan also needs `read_only: true`. Drivers reports need integer `schema_version` `1`. A refused report marks the module `PARCIAL`.
6. `install.sh` copies the panel launcher, package tree, and desktop entry. Engines and Polkit helpers stay outside this installer.

---

## Identity

Obsidian/Crimson tokens in [`ui/preceptor_panel/theme.py`](./ui/preceptor_panel/theme.py):

| Token | Value |
| :--- | :--- |
| Background | `#171A20` |
| Card | `#11141B` |
| Hairline | `#2B3242` |
| Accent | `#D11F2C` |
| Eyebrow | `#E02432` |
| Primary button | `#C82330` |
| Text | `#ECEAE4` |

The window icon loads `/usr/share/icons/hicolor/scalable/apps/preceptor-logo.svg` or the 512x512 PNG when those files exist.

---

## Prerequisites

- Linux desktop session with a display
- `python3`
- Distro package `python-pyqt6`
- Resolvable engines `preceptor-cve-center`, `preceptor-perf-center`, and `preceptor-drivers`
- Optional `preceptor-security-center` for CVE apply

On Arch Linux / CachyOS / Preceptor OS:

```bash
sudo pacman -S --needed python-pyqt6
```

A missing engine leaves that module `PARCIAL`. The other modules still scan.

---

## Open the window

From a clone of this repository:

```bash
python3 ui/preceptor-panel
```

`--help` prints `Usage: preceptor-panel` and exits `0`.

User install, then launch from `PATH` (`~/.local/bin` must be on `PATH`):

```bash
./install.sh --user && preceptor-panel
```

---

## Install

```bash
./install.sh --help
```

| Mode | Command | Layout |
| :--- | :--- | :--- |
| User | `./install.sh --user` | `~/.local/bin/preceptor-panel`, `~/.local/share/preceptor-panel/`, `~/.local/share/applications/preceptor-panel.desktop` |
| System | `./install.sh` | `/usr/local/bin/preceptor-panel`, `/usr/local/share/preceptor-panel/`, `/usr/share/applications/preceptor-panel.desktop` (root or `sudo`) |
| Uninstall user | `./install.sh --user --uninstall` | Removes the user layout |
| Uninstall both | `./install.sh --uninstall` | Removes the user layout and, with root or `sudo`, the system layout |

The desktop entry is [`packaging/preceptor-panel.desktop`](./packaging/preceptor-panel.desktop) (`Exec=preceptor-panel`, `Icon=preceptor-logo`).

---

## Engine resolution

Lookup order for each engine:

1. Environment override, if set: `PRECEPTOR_CVE_ENGINE`, `PRECEPTOR_PERF_ENGINE`, `PRECEPTOR_DRIVERS_ENGINE`, `PRECEPTOR_SECURITY_CENTER`
2. Sibling clone `target/release/<binary>` next to this repository
3. `/usr/bin`, `/usr/local/bin`, `~/.local/bin`
4. `PATH`

An override must be an absolute local executable. URLs are rejected. Home is `Path.home()`.

---

## Argv the panel runs

| Action | Argv | Timeout |
| :--- | :--- | :--- |
| Security scan | `preceptor-cve-center scan --json` | 90 s |
| Performance scan | `preceptor-perf-center scan --json` | 30 s |
| Drivers scan | `preceptor-drivers --offline --json scan` | 30 s |
| Drivers lookup | `preceptor-drivers --offline --json lookup` | 30 s |
| Drivers plan | `preceptor-drivers --offline --json plan` | 30 s |
| Performance apply | `preceptor-perf-center apply --confirm` | 180 s |
| Performance revert | `preceptor-perf-center revert --confirm` | 180 s |
| Drivers apply | `preceptor-drivers --offline --json apply --yes` | 180 s |
| Open Security Center | `preceptor-security-center` | detached |

CLI usage stays documented in the engine repositories, including flags and helper contracts.

---

## Tests

No display required:

```bash
python3 -m py_compile ui/preceptor-panel
find ui/preceptor_panel -name '*.py' -print0 | xargs -0 python3 -m py_compile
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

---

## Layout

```
install.sh
packaging/preceptor-panel.desktop
ui/preceptor-panel
ui/preceptor_panel/
tests/
LICENSE
README.md
README.pt-BR.md
```

---

## License

Licensed under the [MIT License](./LICENSE). Copyright 2026 Erik Tonon and Preceptor OS Contributors.
