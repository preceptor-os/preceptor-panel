# Preceptor Panel (`preceptor-panel`)

Unprivileged native window for host findings from the CVE, Perf, and Drivers engines. Version `0.1.0`.

Caminho A is the native runtime. The window is Kirigami/QML on a C++ host. Scan, hide, updates, and confirmed apply live in the Rust crate `preceptor-panel-core`. PyQt6 is no longer the runtime.

This repository is the desktop successor of the old Security Center and Performance Center windows. Those PyQt6 shells moved here. The CVE, Perf, and Drivers engines stay in their own repositories.

Portuguese documentation: [README.pt-BR.md](./README.pt-BR.md).

Public target: [https://github.com/preceptor-os/preceptor-panel](https://github.com/preceptor-os/preceptor-panel).

This repository ships the panel only. The engines stay in their own repositories:

| Binary | Role | Repository |
| :--- | :--- | :--- |
| `preceptor-cve-center` | CVE scan with CISA KEV and boot-health checks | [preceptor-cve-center](https://github.com/preceptor-os/preceptor-cve-center) |
| `preceptor-perf-center` | Performance scan | [preceptor-perf-center](https://github.com/preceptor-os/preceptor-perf-center) |
| `preceptor-drivers` | Offline hardware inventory | [preceptor-drivers](https://github.com/preceptor-os/preceptor-drivers) |

The panel asks `preceptor-panel-core` to exec locked engine argv lists and parse JSON. Confirmed apply for updates, performance modes, and drivers stays behind that core. Engine sources stay in those repositories.

---

## Runtime

| Layer | Path | Role |
| :--- | :--- | :--- |
| Launcher | [`ui/preceptor-panel`](./ui/preceptor-panel) | Shell script that execs `native/build/preceptor-panel` |
| Host | [`native/src/main.cpp`](./native/src/main.cpp), [`native/src/panelcontroller.cpp`](./native/src/panelcontroller.cpp) | Qt 6 + KF6 Kirigami process; starts the core with `QProcess` |
| UI | [`native/qml/`](./native/qml/) | Sidebar, search, categories, content page |
| Core | [`core/`](./core/) | `preceptor-panel-core` runs scan and snapshot, then hide and unhide |

```mermaid
flowchart LR
    Launcher[ui/preceptor-panel]
    Host[native/build/preceptor-panel]
    Core[preceptor-panel-core]
    CVE[preceptor-cve-center]
    Perf[preceptor-perf-center]
    Drv[preceptor-drivers]
    Disk["XDG config: last-scan.json and hidden.json"]
    Launcher --> Host
    Host -->|"scan / snapshot / hide / unhide"| Core
    Core -->|"scan --json"| CVE
    Core -->|"scan --json"| Perf
    Core -->|"--offline --json --lang scan"| Drv
    Core --> Disk
```

Host lookup for `preceptor-panel-core` starts next to the native binary, then checks `core/target/release` and `core/target/debug` in the checkout, then `PATH`.

---

## Window

Navigation follows KDE Plasma System Settings. The left sidebar holds search and category rows. The content page sits on the right.

Categories: Overview, Security, Updates, Performance, Drivers, Knight, Hidden, Settings.

Sidebar search filters category labels and finding text. `Ctrl+F` focuses the search field.

Overview shows the aggregate gate (`LIMPO`, `ATENCAO`, `BLOQUEADO`, or `PARCIAL`) with FAIL / WARN / PASS counts, one row per module, and the merged finding list. Each module page shows that module gate and its findings. Hidden lists findings the operator hid.

KPI strip on every page except Hidden: FAIL, WARN, PASS, CRITICAL, KEV, HIDDEN. Hidden findings leave the gate and those KPIs until they are shown again.

Selecting a row opens a detail pane. The pane shows status, severity, module, id, evidence, and recommendation. Hidden rows also show the hide reason.

Default locale is Portuguese (`pt`). The sidebar button or `Ctrl+L` switches chrome and findings to English. Finding text and hide-reason labels follow the locale. `F5` runs Scan all. Startup loads the last snapshot, then runs Scan all. Scan on a module page currently runs the same full scan as Scan all.

Hide opens a dialog. The default reason is `vendor_wait` (`Aguardando atualização do fabricante` in Portuguese, `Waiting for vendor update` in English). The dialog also offers `accepted`, `deferred`, and `false_positive`. Confirm writes the hide record. Cancel leaves the record unchanged. Hidden lists each hidden finding with Unhide.

---

## Hide and persistence

Hide does not delete the finding from the engine scan. The core stores the hide overlay and rebuilds the snapshot from the last scan plus that overlay.

| File | Path | Mode |
| :--- | :--- | :--- |
| Hide overlay | `$XDG_CONFIG_HOME/preceptor-panel/hidden.json`, or `~/.config/preceptor-panel/hidden.json` when `XDG_CONFIG_HOME` is unset | file `0600`, directory `0700` |
| Last scan cache | same directory, `last-scan.json` | file `0600`, directory `0700` |

Writes stay in the user config directory. The panel does not need root to hide or unhide.

A later scan still collects the finding from the engines. If the finding is still in `hidden.json`, it stays on Hidden and stays out of the gate and KPIs.

---

## Invariants

1. Scans call the engine JSON verbs and do not write host package or driver state. Drivers scan always passes `--offline`.
2. The native window runs scan and snapshot, hide and unhide, updates, and confirmed apply. The panel process itself never invokes `pkexec`.
3. Schema refuse is fail-closed. CVE and Perf reports need `schema_version` `"1.0.0"`. A Perf scan also needs `read_only: true`. Drivers reports need integer `schema_version` `1`. A refused report marks the module `PARCIAL`. The host accepts a core snapshot only when `schema_version` is integer `1`.
4. The panel process is the C++ Kirigami host. Electron is absent. The process binds no TCP port and does not invoke `pkexec`. Privileged helpers belong to the engine repositories when an engine needs them.
5. Engine overrides must be absolute local executables. URLs and RFC1918 literals in the engine path are refused.

---

## Identity

Obsidian/Crimson tokens sit on the Plasma navigation layout:

| Token | Value | Where |
| :--- | :--- | :--- |
| Background | `#171A20` | window and content page |
| Card / sidebar | `#11141B` | sidebar, finding rows, KPI cells, detail pane |
| Hairline | `#2B3242` | borders and the sidebar divider |
| Accent | `#D11F2C` | highlight, selected row, category marker |
| Eyebrow | `#E02432` | `PRECEPTOR OS` label |
| Text | `#ECEAE4` | body text |
| Qt style | `org.kde.desktop` | set in [`native/src/main.cpp`](./native/src/main.cpp) |

---

## Prerequisites

- Linux desktop session with a display
- Rust toolchain (`cargo`)
- CMake 3.16 or newer and a C++17 compiler
- Qt 6 modules Core, Gui, Qml, Quick
- KDE Frameworks 6 Kirigami
- Resolvable engines listed in the table at the top of this file

A missing engine leaves that module `PARCIAL`. The other modules still scan.

---

## Open the window

From a clone of this repository:

```bash
cargo build --release --manifest-path core/Cargo.toml && cmake -S native -B native/build && cmake --build native/build && ./ui/preceptor-panel
```

If `native/build/preceptor-panel` is missing, the launcher prints the cmake build line and exits `1`.

`--help` on the native binary or the launcher prints Qt usage, including `--verify-shots <dir>`, and exits `0` when a display or `QT_QPA_PLATFORM=offscreen` is available.

Core CLI, after the release build:

```bash
./core/target/release/preceptor-panel-core --help
./core/target/release/preceptor-panel-core scan --json --lang pt
./core/target/release/preceptor-panel-core snapshot --json --lang en
./core/target/release/preceptor-panel-core hide --module security --id FINDING_ID
./core/target/release/preceptor-panel-core unhide --module security --id FINDING_ID
./core/target/release/preceptor-panel-core hide-list --json
```

`scan` and `snapshot` require `--json`. `--lang` accepts `pt` or `en`. `hide` defaults `--reason` to `vendor_wait`.

---

## Install

[`install.sh`](./install.sh) builds the Kirigami window and `preceptor-panel-core`, then installs those two binaries and the desktop entry. The build requires `cargo`, `cmake`, Qt 6 Core/Gui/Qml/Quick, and KF6 Kirigami. QML is compiled into `preceptor-panel`. The script does not install the CVE, Perf, or Drivers engines.

User install, no root:

```bash
./install.sh --user
```

| Artifact | Path |
| :--- | :--- |
| Window | `~/.local/bin/preceptor-panel` |
| Core | `~/.local/bin/preceptor-panel-core` |
| Desktop entry | `~/.local/share/applications/preceptor-panel.desktop` |

Put `~/.local/bin` on `PATH` so the desktop `Exec=preceptor-panel` resolves. The installed window binary is `preceptor-panel`. The checkout launcher [`ui/preceptor-panel`](./ui/preceptor-panel) still execs `native/build/preceptor-panel`.

System-wide install uses root or `sudo`:

```bash
./install.sh
```

| Artifact | Path |
| :--- | :--- |
| Window | `/usr/local/bin/preceptor-panel` |
| Core | `/usr/local/bin/preceptor-panel-core` |
| Desktop entry | `/usr/share/applications/preceptor-panel.desktop` |

```bash
./install.sh --help
./install.sh --user --uninstall
./install.sh --uninstall
```

`--user --uninstall` removes the user prefixes. `--uninstall` without `--user` also removes the system prefixes.

Desktop entry: [`packaging/preceptor-panel.desktop`](./packaging/preceptor-panel.desktop) (`Exec=preceptor-panel`, `Icon=preceptor-panel`).

---

## Engine resolution

Lookup order for each engine, implemented in [`core/src/resolve.rs`](./core/src/resolve.rs):

1. Environment override, if set: `PRECEPTOR_CVE_ENGINE` for CVE, `PRECEPTOR_PERF_ENGINE` for Perf, `PRECEPTOR_DRIVERS_ENGINE` for Drivers
2. Sibling clone `target/release/<binary>` next to this repository
3. `/usr/bin`, `/usr/local/bin`, `~/.local/bin`
4. `PATH`

An override must be an absolute local executable. URLs are rejected.

| Variable | Default |
| :--- | :--- |
| `PRECEPTOR_CVE_ENGINE` | unset; resolver search |
| `PRECEPTOR_PERF_ENGINE` | unset; resolver search |
| `PRECEPTOR_DRIVERS_ENGINE` | unset; resolver search |
| `XDG_CONFIG_HOME` | unset; hide and last-scan files go under `~/.config/preceptor-panel/` |
| `HOME` | required when `XDG_CONFIG_HOME` is unset |

---

## Argv the core runs

| Action | Argv | Timeout |
| :--- | :--- | :--- |
| Security scan | `preceptor-cve-center scan --json` | 90 s |
| Security offline scan | `preceptor-cve-center scan --json --offline` | 90 s |
| Performance scan | `preceptor-perf-center scan --json` | 30 s |
| Drivers scan | `preceptor-drivers --offline --json --lang <pt\|en> scan` | 30 s |
| Confirmed update | `preceptor-update-dispatch --json apply --provider <pacman\|flatpak\|antigravity> --confirm` | 1800 s |
| Performance plan | `preceptor-perf-center plan --json` | 30 s |
| Performance apply | `preceptor-perf-center apply --confirm --json` | 180 s |
| Performance revert | `preceptor-perf-center revert --confirm --json` | 180 s |
| Drivers plan | `preceptor-drivers --offline --json --lang <pt\|en> plan` | 30 s |
| Drivers apply | `preceptor-drivers --offline --json --lang <pt\|en> apply --yes` | 180 s |

CLI usage stays documented in the engine repositories, including flags and helper contracts.

---

## Tests

Native suite, no display required:

```bash
cargo test --manifest-path core/Cargo.toml --locked
```

Python tests under [`tests/`](./tests/) remain as a residual suite for the previous `preceptor_panel` adapters.

GitHub Actions ([`.github/workflows/ci.yml`](./.github/workflows/ci.yml)) and GitLab CI ([`.gitlab-ci.yml`](./.gitlab-ci.yml)) run `cargo test --manifest-path core/Cargo.toml --locked`. When `ui/preceptor_panel` is still present, those jobs also compile that leftover package and run `tests/`. P3 builds `preceptor-panel-core` with `--locked` and tries the Kirigami CMake build. If Kirigami is missing on the runner, P3 degrades to a core CLI smoke: `hide-list --json` and a check that the process binds no TCP port.

---

## Layout

```
core/Cargo.toml
core/src/
core/i18n/
core/tests/
native/CMakeLists.txt
native/src/
native/qml/
ui/preceptor-panel
packaging/preceptor-panel.desktop
tests/fixtures/
install.sh
LICENSE
README.md
README.pt-BR.md
```

`ui/preceptor_panel/` remains on disk as the previous PyQt6 package. The launcher does not import that tree.

---

## Status

| Item | State |
| :--- | :--- |
| Native Kirigami/QML window on the C++ host with the Rust core | implemented |
| Plasma-style sidebar with search, categories, and a content page | implemented |
| Locale `pt` default; English toggle; findings follow locale | implemented |
| Hide with default `vendor_wait`; Hidden list; Unhide; user-config persistence | implemented |
| Scan keeps hidden findings in the overlay | implemented |
| Checkout launch via cargo, cmake, `./ui/preceptor-panel` | implemented |
| Native `install.sh` (`--user` writes `~/.local` without root) | implemented |
| CI: `cargo test --locked`; Kirigami build, or core CLI smoke when Kirigami is missing | implemented |
| Updates, Knight toggle, settings, and confirmed apply from the panel window | implemented |
| Performance modes Work, Gaming, and Battery saver | implemented |

---

## Changelog

### 2027-01-01

- Documented the panel as the desktop successor of the old Security Center and Performance Center windows.
- Documented updates, Knight, settings, confirmed apply, and Work / Gaming / Battery saver modes.

### 2026-12-31

- Documented Caminho A as the native Kirigami/QML + C++ host + `preceptor-panel-core` runtime.
- Recorded that PyQt6 is no longer the runtime.
- Documented hide and Unhide, locale, and user-config persistence.
- Documented native `install.sh`: cargo, cmake, Qt 6, Kirigami; installs `preceptor-panel` and `preceptor-panel-core`; `--user` without root.
- Documented CI: `cargo test --locked`, Kirigami build attempt, core CLI smoke when Kirigami is absent on the runner.
- Native test command now includes `--locked`.

---

## License

Licensed under the [MIT License](./LICENSE). Copyright 2026 Erik Tonon and Preceptor OS Contributors.
