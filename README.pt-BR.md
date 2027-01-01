# Painel Preceptor (`preceptor-panel`)

Janela nativa sem privilégio para achados do host vindos dos motores CVE, Perf e Drivers. Versão `0.1.0`.

O Caminho A é o runtime nativo. A janela é Kirigami/QML sobre um host C++. Scan, ocultação, atualizações e apply confirmado ficam na crate Rust `preceptor-panel-core`. PyQt6 deixou de ser o runtime.

Este repositório é o sucessor desktop das antigas janelas Central de Segurança e Central de Performance. Essas shells PyQt6 migraram para cá. Os motores CVE, Perf e Drivers continuam nos repositórios próprios.

Documentação em inglês: [README.md](./README.md).

Alvo público: [https://github.com/preceptor-os/preceptor-panel](https://github.com/preceptor-os/preceptor-panel).

Este repositório entrega só o painel. Os motores ficam nos repositórios próprios:

| Binário | Papel | Repositório |
| :--- | :--- | :--- |
| `preceptor-cve-center` | Scan CVE com CISA KEV e checks de saúde de boot | [preceptor-cve-center](https://github.com/preceptor-os/preceptor-cve-center) |
| `preceptor-perf-center` | Scan de desempenho | [preceptor-perf-center](https://github.com/preceptor-os/preceptor-perf-center) |
| `preceptor-drivers` | Inventário offline de hardware | [preceptor-drivers](https://github.com/preceptor-os/preceptor-drivers) |

O painel pede ao `preceptor-panel-core` para executar listas de argv travadas dos motores e interpretar JSON. O apply confirmado de atualizações, modos de desempenho e drivers passa por esse core. O código dos motores permanece nesses repositórios.

---

## Runtime

| Camada | Caminho | Papel |
| :--- | :--- | :--- |
| Launcher | [`ui/preceptor-panel`](./ui/preceptor-panel) | Script shell que executa `native/build/preceptor-panel` |
| Host | [`native/src/main.cpp`](./native/src/main.cpp), [`native/src/panelcontroller.cpp`](./native/src/panelcontroller.cpp) | Processo Qt 6 + KF6 Kirigami; inicia o core com `QProcess` |
| UI | [`native/qml/`](./native/qml/) | Barra lateral, busca, categorias, página de conteúdo |
| Core | [`core/`](./core/) | `preceptor-panel-core` executa scan e snapshot, depois hide e unhide |

```mermaid
flowchart LR
    Launcher[ui/preceptor-panel]
    Host[native/build/preceptor-panel]
    Core[preceptor-panel-core]
    CVE[preceptor-cve-center]
    Perf[preceptor-perf-center]
    Drv[preceptor-drivers]
    Disk["config XDG: last-scan.json e hidden.json"]
    Launcher --> Host
    Host -->|"scan / snapshot / hide / unhide"| Core
    Core -->|"scan --json"| CVE
    Core -->|"scan --json"| Perf
    Core -->|"--offline --json --lang scan"| Drv
    Core --> Disk
```

A busca do host por `preceptor-panel-core` começa ao lado do binário nativo, depois confere `core/target/release` e `core/target/debug` no checkout, depois o `PATH`.

---

## Janela

A navegação segue o Plasma System Settings do KDE. A barra lateral à esquerda guarda a busca e as linhas de categoria. A página de conteúdo fica à direita.

Categorias: Visão geral, Segurança, Atualizações, Desempenho, Drivers, Knight, Ocultos, Configurações.

A busca da barra lateral filtra rótulos de categoria e o texto do achado. `Ctrl+F` foca o campo de busca.

A Visão geral mostra o gate agregado (`LIMPO`, `ATENCAO`, `BLOQUEADO` ou `PARCIAL`) com as contagens FAIL / WARN / PASS, uma linha por módulo e a lista unificada de achados. Cada página de módulo mostra o gate daquele módulo e os achados da seção. Ocultos lista os achados que o operador ocultou.

A faixa de KPIs aparece em todas as páginas, exceto Ocultos: FAIL, WARN, PASS, CRÍTICAS, KEV, OCULTOS. Achado oculto sai do gate e desses KPIs até ser reexibido.

Selecionar uma linha abre o painel de detalhe. O painel mostra status, severidade, módulo, id, evidência e recomendação. Linhas ocultas também mostram o motivo.

O locale padrão é português (`pt`). O botão da barra lateral ou `Ctrl+L` troca o chrome e os achados para inglês. O texto do achado e os rótulos de motivo seguem o locale. `F5` executa Varrer tudo. A abertura carrega o último snapshot e em seguida executa Varrer tudo. Varrer numa página de módulo hoje dispara o mesmo scan completo de Varrer tudo.

Ocultar abre um diálogo. O motivo padrão é `vendor_wait` (`Aguardando atualização do fabricante` em português, `Waiting for vendor update` em inglês). O diálogo também oferece `accepted`, `deferred` e `false_positive`. Confirmar grava o registro de ocultação. Cancelar deixa o registro inalterado. Ocultos lista cada achado oculto com Reexibir.

---

## Ocultar e persistência

Ocultar não apaga o achado do scan do motor. O core guarda a sobreposição de ocultos e reconstrói o snapshot a partir do último scan mais essa sobreposição.

| Arquivo | Caminho | Modo |
| :--- | :--- | :--- |
| Sobreposição de ocultos | `$XDG_CONFIG_HOME/preceptor-panel/hidden.json`, ou `~/.config/preceptor-panel/hidden.json` quando `XDG_CONFIG_HOME` não está definido | arquivo `0600`, diretório `0700` |
| Cache do último scan | o mesmo diretório, `last-scan.json` | arquivo `0600`, diretório `0700` |

A gravação fica no diretório de configuração do usuário. O painel não precisa de root para ocultar ou reexibir.

Um scan posterior ainda coleta o achado nos motores. Se o achado continua em `hidden.json`, permanece em Ocultos e fora do gate e dos KPIs.

---

## Invariantes

1. Os scans chamam os verbos JSON dos motores e não gravam estado de pacote ou driver no host. O scan de Drivers sempre passa `--offline`.
2. A janela nativa executa scan e snapshot, oculta e reexibe, atualizações e apply confirmado. O processo do painel em si nunca invoca `pkexec`.
3. Recusa de schema falha fechada. Relatórios CVE e Perf exigem `schema_version` `"1.0.0"`. Um scan Perf também exige `read_only: true`. Relatórios Drivers exigem `schema_version` inteiro `1`. Relatório recusado marca o módulo `PARCIAL`. O host aceita snapshot do core só quando `schema_version` é o inteiro `1`.
4. O processo do painel é o host C++ Kirigami. Electron está ausente. O processo não abre porta TCP e não invoca `pkexec`. Helpers privilegiados, quando um motor precisa deles, pertencem aos repositórios dos motores.
5. Overrides de motor precisam ser executáveis locais absolutos. URLs e literais RFC1918 no caminho do motor são recusados.

---

## Identidade

Os tokens Obsidian/Crimson convivem com o layout de navegação Plasma:

| Token | Valor | Onde |
| :--- | :--- | :--- |
| Fundo | `#171A20` | janela e página de conteúdo |
| Cartão / barra lateral | `#11141B` | barra lateral, linhas de achado, células de KPI, painel de detalhe |
| Hairline | `#2B3242` | bordas e o divisor da barra lateral |
| Acento | `#D11F2C` | destaque, linha selecionada, marcador de categoria |
| Eyebrow | `#E02432` | rótulo `PRECEPTOR OS` |
| Texto | `#ECEAE4` | texto de corpo |
| Estilo Qt | `org.kde.desktop` | definido em [`native/src/main.cpp`](./native/src/main.cpp) |

---

## Pré-requisitos

- Sessão desktop Linux com display
- Toolchain Rust (`cargo`)
- CMake 3.16 ou mais novo e compilador C++17
- Módulos Qt 6 Core, Gui, Qml, Quick
- KDE Frameworks 6 Kirigami
- Motores resolvíveis listados na tabela do início deste arquivo

Motor ausente deixa esse módulo `PARCIAL`. Os outros módulos ainda varrem.

---

## Abrir a janela

A partir de um clone deste repositório:

```bash
cargo build --release --manifest-path core/Cargo.toml && cmake -S native -B native/build && cmake --build native/build && ./ui/preceptor-panel
```

Se `native/build/preceptor-panel` estiver ausente, o launcher imprime a linha de build do cmake e sai com `1`.

`--help` no binário nativo ou no launcher imprime o uso do Qt, incluindo `--verify-shots <dir>`, e sai com `0` quando há display ou `QT_QPA_PLATFORM=offscreen`.

CLI do core, depois do build release:

```bash
./core/target/release/preceptor-panel-core --help
./core/target/release/preceptor-panel-core scan --json --lang pt
./core/target/release/preceptor-panel-core snapshot --json --lang en
./core/target/release/preceptor-panel-core hide --module security --id FINDING_ID
./core/target/release/preceptor-panel-core unhide --module security --id FINDING_ID
./core/target/release/preceptor-panel-core hide-list --json
```

`scan` e `snapshot` exigem `--json`. `--lang` aceita `pt` ou `en`. `hide` usa `--reason` padrão `vendor_wait`.

---

## Instalação

[`install.sh`](./install.sh) compila a janela Kirigami e o `preceptor-panel-core`, depois instala esses dois binários e a entrada desktop. O build exige `cargo`, `cmake`, Qt 6 Core/Gui/Qml/Quick e KF6 Kirigami. O QML entra compilado em `preceptor-panel`. O script não instala os motores CVE, Perf ou Drivers.

Instalação de usuário, sem root:

```bash
./install.sh --user
```

| Artefato | Caminho |
| :--- | :--- |
| Janela | `~/.local/bin/preceptor-panel` |
| Core | `~/.local/bin/preceptor-panel-core` |
| Entrada desktop | `~/.local/share/applications/preceptor-panel.desktop` |

Coloque `~/.local/bin` no `PATH` para o `Exec=preceptor-panel` da entrada desktop resolver. O binário instalado da janela é `preceptor-panel`. O launcher do checkout [`ui/preceptor-panel`](./ui/preceptor-panel) continua executando `native/build/preceptor-panel`.

A instalação no sistema usa root ou `sudo`:

```bash
./install.sh
```

| Artefato | Caminho |
| :--- | :--- |
| Janela | `/usr/local/bin/preceptor-panel` |
| Core | `/usr/local/bin/preceptor-panel-core` |
| Entrada desktop | `/usr/share/applications/preceptor-panel.desktop` |

```bash
./install.sh --help
./install.sh --user --uninstall
./install.sh --uninstall
```

`--user --uninstall` remove os prefixos de usuário. `--uninstall` sem `--user` também remove os prefixos de sistema.

Entrada desktop: [`packaging/preceptor-panel.desktop`](./packaging/preceptor-panel.desktop) (`Exec=preceptor-panel`, `Icon=preceptor-panel`).

---

## Resolução dos motores

Ordem de procura de cada motor, implementada em [`core/src/resolve.rs`](./core/src/resolve.rs):

1. Override de ambiente, se definido: `PRECEPTOR_CVE_ENGINE` para CVE, `PRECEPTOR_PERF_ENGINE` para Perf, `PRECEPTOR_DRIVERS_ENGINE` para Drivers
2. Clone irmão `target/release/<binário>` ao lado deste repositório
3. `/usr/bin`, `/usr/local/bin`, `~/.local/bin`
4. `PATH`

O override precisa ser um executável local absoluto. URLs são recusadas.

| Variável | Padrão |
| :--- | :--- |
| `PRECEPTOR_CVE_ENGINE` | indefinida; busca do resolvedor |
| `PRECEPTOR_PERF_ENGINE` | indefinida; busca do resolvedor |
| `PRECEPTOR_DRIVERS_ENGINE` | indefinida; busca do resolvedor |
| `XDG_CONFIG_HOME` | indefinida; ocultos e último scan vão para `~/.config/preceptor-panel/` |
| `HOME` | obrigatória quando `XDG_CONFIG_HOME` não está definida |

---

## Argv que o core executa

| Ação | Argv | Tempo limite |
| :--- | :--- | :--- |
| Scan de segurança | `preceptor-cve-center scan --json` | 90 s |
| Scan de segurança offline | `preceptor-cve-center scan --json --offline` | 90 s |
| Scan de desempenho | `preceptor-perf-center scan --json` | 30 s |
| Scan de drivers | `preceptor-drivers --offline --json --lang <pt\|en> scan` | 30 s |
| Atualização confirmada | `preceptor-update-dispatch --json apply --provider <pacman\|flatpak\|antigravity> --confirm` | 1800 s |
| Plano de desempenho | `preceptor-perf-center plan --json` | 30 s |
| Apply de desempenho | `preceptor-perf-center apply --confirm --json` | 180 s |
| Revert de desempenho | `preceptor-perf-center revert --confirm --json` | 180 s |
| Plano de drivers | `preceptor-drivers --offline --json --lang <pt\|en> plan` | 30 s |
| Apply de drivers | `preceptor-drivers --offline --json --lang <pt\|en> apply --yes` | 180 s |

O uso da CLI continua documentado nos repositórios dos motores, incluindo flags e contratos de helper.

---

## Testes

Suíte nativa, sem display:

```bash
cargo test --manifest-path core/Cargo.toml --locked
```

Os testes Python em [`tests/`](./tests/) permanecem como suíte residual dos adapters `preceptor_panel` anteriores.

GitHub Actions ([`.github/workflows/ci.yml`](./.github/workflows/ci.yml)) e GitLab CI ([`.gitlab-ci.yml`](./.gitlab-ci.yml)) executam `cargo test --manifest-path core/Cargo.toml --locked`. Quando `ui/preceptor_panel` ainda está presente, esses jobs também compilam esse pacote residual e rodam `tests/`. O P3 compila `preceptor-panel-core` com `--locked` e tenta o build CMake do Kirigami. Se o Kirigami faltar no runner, o P3 degrada para smoke CLI do core: `hide-list --json` e a checagem de que o processo não abre porta TCP.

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

`ui/preceptor_panel/` permanece no disco como o pacote PyQt6 anterior. O launcher não importa essa árvore.

---

## Estado

| Item | Estado |
| :--- | :--- |
| Janela nativa Kirigami/QML no host C++ com o core Rust | implementado |
| Barra lateral Plasma com busca e categorias; página de conteúdo à direita | implementado |
| Locale `pt` padrão; troca para inglês; achados seguem o locale | implementado |
| Ocultar com padrão `vendor_wait`; lista Ocultos; Reexibir; persistência na config do usuário | implementado |
| Scan mantém achados ocultos na sobreposição | implementado |
| Abertura no checkout via cargo, cmake, `./ui/preceptor-panel` | implementado |
| `install.sh` nativo (`--user` grava em `~/.local` sem root) | implementado |
| CI: `cargo test --locked`; build Kirigami, ou smoke CLI do core quando o Kirigami falta | implementado |
| Atualizações, Knight, configurações e apply confirmado na janela do painel | implementado |
| Modos de desempenho Trabalho, Jogo e Economia de bateria | implementado |

---

## Changelog

### 2027-01-01

- Documentado o painel como sucessor desktop das antigas janelas Central de Segurança e Central de Performance.
- Documentados atualizações, Knight, configurações, apply confirmado e os modos Trabalho / Jogo / Economia de bateria.

### 2026-12-31

- Documentado o Caminho A como runtime nativo Kirigami/QML + host C++ + `preceptor-panel-core`.
- Registrado que PyQt6 deixou de ser o runtime.
- Documentados ocultar e Reexibir. Locale e persistência na config do usuário também entram.
- Documentado o `install.sh` nativo: cargo, cmake, Qt 6, Kirigami; instala `preceptor-panel` e `preceptor-panel-core`; `--user` sem root.
- Documentado o CI: `cargo test --locked`, tentativa de build Kirigami, smoke CLI do core quando o Kirigami falta no runner.
- O comando da suíte nativa agora inclui `--locked`.

---

## Licença

Licenciado sob a [Licença MIT](./LICENSE). Copyright 2026 Erik Tonon and Preceptor OS Contributors.
