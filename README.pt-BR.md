# Painel Preceptor (`preceptor-panel`)

[![Repositório](https://img.shields.io/badge/Preceptor_OS-Painel_do_Host-D11F2C?style=for-the-badge)](https://github.com/preceptor-os/preceptor-panel)
[![Desktop](https://img.shields.io/badge/PyQt6-Obsidian_Crimson-171A20?style=for-the-badge)](#identidade)
[![Licença: MIT](https://img.shields.io/badge/Licenca-MIT-282C35?style=for-the-badge)](./LICENSE)

Janela PyQt6 sem privilégio para achados do host vindos do motor CVE, do motor Perf e do motor Drivers. Versão `0.1.0`.

Documentação em inglês: [README.md](./README.md).

Alvo público: [https://github.com/preceptor-os/preceptor-panel](https://github.com/preceptor-os/preceptor-panel).

Este repositório entrega só o painel. Os motores ficam nos repositórios próprios:

| Binário | Papel | Repositório |
| :--- | :--- | :--- |
| `preceptor-cve-center` | Scan CVE com CISA KEV e checks de saúde de boot | [preceptor-cve-center](https://github.com/preceptor-os/preceptor-cve-center) |
| `preceptor-perf-center` | Scan de desempenho e apply ou revert confirmado | [preceptor-perf-center](https://github.com/preceptor-os/preceptor-perf-center) |
| `preceptor-drivers` | Inventário offline de hardware e apply confirmado | [preceptor-drivers](https://github.com/preceptor-os/preceptor-drivers) |
| `preceptor-security-center` | Janela de apply CVE (irmã do motor CVE) | [preceptor-cve-center](https://github.com/preceptor-os/preceptor-cve-center) |

As CLIs dos motores continuam sendo a interface do operador. O painel executa esses binários com uma lista de argv travada e interpreta JSON. O código dos motores permanece nos repositórios dos motores.

---

## Janela

Quatro páginas ficam na barra. Visão geral vem primeiro, depois Segurança, depois Desempenho, depois Drivers.

A Visão geral mostra o gate agregado (`LIMPO`, `ATENCAO`, `BLOQUEADO` ou `PARCIAL`) com as contagens FAIL/WARN/PASS e um cartão por módulo. A tabela unificada é Achado / Recomendação; a Visão geral também imprime Módulo, e cada linha guarda Status e Severidade.

Segurança lista achados CVE e checks de saúde. As contagens CRITICAL e KEV ficam acima da tabela Achado / Recomendação. O plano de update CVE é texto só de leitura. Abrir Security Center inicia `preceptor-security-center`.

Desempenho usa a mesma tabela Achado / Recomendação e mostra o plano de apply. Aplicar e Reverter permanecem fechados até existir um scan com schema válido. O apply também fecha quando a confiança do helper está `FAIL`.

Drivers executa um scan offline. Lookup e Plano são botões separados. Aplicar permanece fechado até existir um scan com schema válido.

Selecionar uma linha preenche o painel de detalhe formatado. O painel mostra o título e, em campos rotulados, status, severidade, módulo, id, evidência e recomendação.

Cada seção guarda o próprio subtítulo no cabeçalho e uma linha de status abaixo das páginas. A Visão geral informa o gate agregado e a contagem de achados. Uma página de módulo informa aquele gate e o número de linhas, ou o texto de espera e erro enquanto o scan está pendente.

O locale padrão é português (PT-BR). O botão da barra ou `Ctrl+L` troca chrome, achados, evidências, recomendações e planos para inglês. `F5` varre de novo a seção atual. A abertura executa Varrer tudo. Varrer tudo fica no cabeçalho como botão secundário. Varrer numa página de módulo é a ação primária.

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
    Panel -->|"arranque destacado"| Sec
```

---

## Invariantes

1. Os scans chamam os verbos JSON dos motores e não gravam estado no host. Os verbos de leitura de Drivers sempre passam `--offline`.
2. Aplicar e Reverter em Desempenho, mais Aplicar em Drivers, abrem um diálogo com o plano e o argv exato. Depois de Sim o painel executa `preceptor-perf-center apply --confirm`, `preceptor-perf-center revert --confirm` ou `preceptor-drivers --offline --json apply --yes`. Cancelar deixa o host inalterado.
3. A seção Segurança mostra o plano de update CVE. O apply completo de CVE é encaminhado a `preceptor-security-center`.
4. O painel é um processo PyQt6. A I/O com os motores usa `subprocess` com lista de argv. O binário do painel não embute Electron e não abre porta TCP. Também não invoca `pkexec`. Helpers privilegiados, quando um motor precisa deles, pertencem aos repositórios dos motores.
5. Recusa de schema falha fechada. Relatórios CVE e Perf exigem `schema_version` `"1.0.0"`. Um scan Perf também exige `read_only: true`. Relatórios Drivers exigem `schema_version` inteiro `1`. Relatório recusado marca o módulo `PARCIAL`.
6. `install.sh` copia o launcher do painel, a árvore do pacote e a entrada desktop. Motores e helpers Polkit ficam fora deste instalador.

---

## Identidade

Tokens Obsidian/Crimson em [`ui/preceptor_panel/theme.py`](./ui/preceptor_panel/theme.py):

| Token | Valor |
| :--- | :--- |
| Fundo | `#171A20` |
| Cartão | `#11141B` |
| Hairline | `#2B3242` |
| Acento | `#D11F2C` |
| Eyebrow | `#E02432` |
| Botão primário | `#C82330` |
| Texto | `#ECEAE4` |

O ícone da janela carrega `/usr/share/icons/hicolor/scalable/apps/preceptor-logo.svg` ou o PNG 512x512 quando esses arquivos existem.

---

## Pré-requisitos

- Sessão desktop Linux com display
- `python3`
- Pacote da distro `python-pyqt6`
- Motores resolvíveis `preceptor-cve-center`, `preceptor-perf-center` e `preceptor-drivers`
- `preceptor-security-center` opcional para apply CVE

Em Arch Linux / CachyOS / Preceptor OS:

```bash
sudo pacman -S --needed python-pyqt6
```

Motor ausente deixa esse módulo `PARCIAL`. Os outros módulos ainda varrem.

---

## Abrir a janela

A partir de um clone deste repositório:

```bash
python3 ui/preceptor-panel
```

`--help` imprime `Usage: preceptor-panel` e sai com `0`.

Instalação de utilizador e arranque pelo `PATH` (`~/.local/bin` precisa estar no `PATH`):

```bash
./install.sh --user && preceptor-panel
```

---

## Instalação

```bash
./install.sh --help
```

| Modo | Comando | Layout |
| :--- | :--- | :--- |
| Utilizador | `./install.sh --user` | `~/.local/bin/preceptor-panel`, `~/.local/share/preceptor-panel/`, `~/.local/share/applications/preceptor-panel.desktop` |
| Sistema | `./install.sh` | `/usr/local/bin/preceptor-panel`, `/usr/local/share/preceptor-panel/`, `/usr/share/applications/preceptor-panel.desktop` (root ou `sudo`) |
| Desinstalar utilizador | `./install.sh --user --uninstall` | Remove o layout de utilizador |
| Desinstalar ambos | `./install.sh --uninstall` | Remove o layout de utilizador e, com root ou `sudo`, o layout de sistema |

A entrada desktop é [`packaging/preceptor-panel.desktop`](./packaging/preceptor-panel.desktop) (`Exec=preceptor-panel`, `Icon=preceptor-logo`).

---

## Resolução dos motores

Ordem de procura de cada motor:

1. Override de ambiente, se definido: `PRECEPTOR_CVE_ENGINE`, `PRECEPTOR_PERF_ENGINE`, `PRECEPTOR_DRIVERS_ENGINE`, `PRECEPTOR_SECURITY_CENTER`
2. Clone irmão `target/release/<binário>` ao lado deste repositório
3. `/usr/bin`, `/usr/local/bin`, `~/.local/bin`
4. `PATH`

O override precisa ser um executável local absoluto. URLs são recusadas. A home vem de `Path.home()`.

---

## Argv que o painel executa

| Ação | Argv | Tempo limite |
| :--- | :--- | :--- |
| Scan de segurança | `preceptor-cve-center scan --json` | 90 s |
| Scan de desempenho | `preceptor-perf-center scan --json` | 30 s |
| Scan de drivers | `preceptor-drivers --offline --json scan` | 30 s |
| Lookup de drivers | `preceptor-drivers --offline --json lookup` | 30 s |
| Plano de drivers | `preceptor-drivers --offline --json plan` | 30 s |
| Apply de desempenho | `preceptor-perf-center apply --confirm` | 180 s |
| Revert de desempenho | `preceptor-perf-center revert --confirm` | 180 s |
| Apply de drivers | `preceptor-drivers --offline --json apply --yes` | 180 s |
| Abrir Security Center | `preceptor-security-center` | destacado |

O uso da CLI continua documentado nos repositórios dos motores, incluindo flags e contratos de helper.

---

## Testes

Sem display:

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

## Licença

Licenciado sob a [Licença MIT](./LICENSE). Copyright 2026 Erik Tonon and Preceptor OS Contributors.
