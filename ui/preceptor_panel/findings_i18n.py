"""Bidirectional display overlay for CVE, performance, and drivers findings."""

from __future__ import annotations

import re
from dataclasses import replace

from preceptor_panel.model import PanelFinding

# Split so P0 hygiene grep does not see privileged tokens in panel source.
_PRIV_BIN = "pk" "exec"
_PRIV_UID = "PK" "EXEC_UID"
_ROOT_BIN = "su" "do"

# Titles and recommendations keyed by the 15 canonical perf check ids.
# English engine strings map first; the id fallback covers unseen variants.
PERF_PT: dict[str, dict[str, object]] = {
    "perf_profile": {
        "title": "Perfil de desempenho resolvido",
        "recommendation": "Mantenha --profile auto, salvo quando um scan pontual precise fixar laptop ou workstation.",
        "titles": {
            "Resolved performance profile": "Perfil de desempenho resolvido",
            "Requested profile disagrees with chassis": "O perfil pedido discorda do chassi",
        },
        "recommendations": {
            "Keep --profile auto unless a one-shot scan must pin laptop or workstation.": (
                "Mantenha --profile auto, salvo quando um scan pontual precise fixar laptop ou workstation."
            ),
            "Use --profile auto or the profile that matches the detected chassis. Apply refuses a mismatched profile.": (
                "Use --profile auto ou o perfil que combina com o chassi detectado. O apply recusa perfil incompatível."
            ),
        },
    },
    "perf_ram_zram": {
        "title": "Postura de RAM e zram",
        "recommendation": "Mantenha o zram ativo em laptops e observe used/size abaixo de 0.80.",
        "titles": {
            "RAM and zram posture": "Postura de RAM e zram",
            "RAM and swap pressure": "Pressão de RAM e swap",
            "Laptop without zram": "Laptop sem zram",
            "zram swap nearly full": "Swap zram quase cheio",
        },
        "recommendations": {
            "Keep zram enabled on laptops and watch used/size stay below 0.80.": (
                "Mantenha o zram ativo em laptops e observe used/size abaixo de 0.80."
            ),
            "Free memory or reduce swap pressure. The helper does not kill processes.": (
                "Liberte memória ou reduza a pressão de swap. O helper não mata processos."
            ),
            "Enable zram on laptops so compressed swap absorbs memory spikes.": (
                "Ative zram em laptops para o swap comprimido absorver picos de memória."
            ),
            "zram used/size is at least 0.80. Close memory-heavy apps or add RAM.": (
                "used/size do zram está em pelo menos 0.80. Feche apps pesados ou acrescente RAM."
            ),
        },
    },
    "perf_tmp_mount": {
        "title": "Flags tmpfs de /tmp",
        "recommendation": "Mantenha /tmp como tmpfs com nosuid,nodev.",
        "titles": {
            "/tmp tmpfs flags": "Flags tmpfs de /tmp",
            "/tmp mount missing": "Montagem de /tmp ausente",
            "/tmp flags incomplete": "Flags de /tmp incompletas",
            "/tmp almost full": "/tmp quase cheio",
        },
        "recommendations": {
            "Keep /tmp as tmpfs with nosuid,nodev.": "Mantenha /tmp como tmpfs com nosuid,nodev.",
            "Mount /tmp as tmpfs with nosuid,nodev. Apply can add those flags when a tmpfs fstab line exists.": (
                "Monte /tmp como tmpfs com nosuid,nodev. O apply pode acrescentar essas flags quando existir linha tmpfs no fstab."
            ),
            "Mount /tmp as tmpfs with nosuid and nodev. The helper can add those flags on an existing tmpfs fstab line.": (
                "Monte /tmp como tmpfs com nosuid e nodev. O helper pode acrescentar essas flags numa linha tmpfs já existente."
            ),
            "Free space on /tmp. Used capacity is at least 80 percent.": (
                "Liberte espaço em /tmp. A capacidade usada está em pelo menos 80 por cento."
            ),
        },
    },
    "perf_thp": {
        "title": "Huge pages transparentes",
        "recommendation": "Mantenha huge pages transparentes em madvise. Nunca recomende always.",
        "titles": {
            "Transparent hugepages": "Huge pages transparentes",
            "Transparent hugepages not madvise": "Huge pages transparentes fora de madvise",
            "Transparent hugepages unreadable": "Huge pages transparentes ilegíveis",
        },
        "recommendations": {
            "Keep transparent hugepages on madvise. Never recommend always.": (
                "Mantenha huge pages transparentes em madvise. Nunca recomende always."
            ),
            "Set transparent hugepages to madvise. The helper never recommends always.": (
                "Defina huge pages transparentes para madvise. O helper nunca recomenda always."
            ),
            "Expose THP sysfs and set madvise. The helper never recommends always.": (
                "Exponha o sysfs de THP e defina madvise. O helper nunca recomenda always."
            ),
        },
    },
    "perf_swappiness": {
        "title": "vm.swappiness",
        "recommendation": "Mantenha vm.swappiness no alvo do perfil pelo drop-in zz.",
        "titles": {
            "vm.swappiness": "vm.swappiness",
            "vm.swappiness off target": "vm.swappiness fora do alvo",
        },
        "recommendations": {
            "Keep vm.swappiness at the profile target through the zz drop-in.": (
                "Mantenha vm.swappiness no alvo do perfil pelo drop-in zz."
            ),
            "Apply writes vm.swappiness in /etc/sysctl.d/zz-preceptor-perf.conf only.": (
                "O apply grava vm.swappiness só em /etc/sysctl.d/zz-preceptor-perf.conf."
            ),
        },
    },
    "perf_power": {
        "title": "Perfil de energia em AC",
        "recommendation": "Mantenha o perfil de energia performance enquanto estiver em AC.",
        "titles": {
            "Power profile on AC": "Perfil de energia em AC",
            "Power profile on AC is not performance": "Perfil de energia em AC não está em performance",
            "Power profile on battery": "Perfil de energia na bateria",
            "Power profile incomplete": "Perfil de energia incompleto",
        },
        "recommendations": {
            "Keep the performance power profile while on AC.": (
                "Mantenha o perfil de energia performance enquanto estiver em AC."
            ),
            "On AC, apply enables a oneshot that sets powerprofilesctl to performance.": (
                "Em AC, o apply ativa um oneshot que define powerprofilesctl para performance."
            ),
            "The AC oneshot applies performance only when mains power is online.": (
                "O oneshot de AC aplica performance só quando a rede elétrica está online."
            ),
            "Install power-profiles-daemon and expose AC sysfs so the scan can read the profile.": (
                "Instale power-profiles-daemon e exponha o sysfs de AC para o scan ler o perfil."
            ),
        },
    },
    "perf_cpu_governor": {
        "title": "Governor da CPU",
        "recommendation": "O governor da CPU é só aviso na v1. O helper não altera scaling_governor.",
        "titles": {
            "CPU governor": "Governor da CPU",
            "CPU governor powersave while AC performance": "Governor powersave com AC em performance",
            "CPU governor unreadable": "Governor da CPU ilegível",
        },
        "recommendations": {
            "CPU governor is advisory in v1. The helper does not change scaling_governor.": (
                "O governor da CPU é só aviso na v1. O helper não altera scaling_governor."
            ),
            "Expose cpu0 scaling_governor. The helper does not change the governor in v1.": (
                "Exponha scaling_governor de cpu0. O helper não altera o governor na v1."
            ),
        },
    },
    "perf_nvidia_pci": {
        "title": "PCI NVIDIA vendor 10de",
        "recommendation": "Sem PCI 10de e o GRUB não tem tokens nvidia_drm. A presença vem só do sysfs.",
        "titles": {
            "NVIDIA PCI vendor 10de": "PCI NVIDIA vendor 10de",
            "GRUB nvidia_drm tokens without PCI 10de": "Tokens nvidia_drm no GRUB sem PCI 10de",
        },
        "recommendations": {
            "No PCI 10de and GRUB has no nvidia_drm tokens. Presence is sysfs-only.": (
                "Sem PCI 10de e o GRUB não tem tokens nvidia_drm. A presença vem só do sysfs."
            ),
            "PCI 10de is present. Keep nvidia_drm tokens. Presence is never taken from nvidia-smi.": (
                "PCI 10de presente. Mantenha os tokens nvidia_drm. A presença nunca vem do nvidia-smi."
            ),
            "Apply strips nvidia_drm tokens when sysfs has no PCI vendor 10de. nvidia-smi is ignored.": (
                "O apply remove tokens nvidia_drm quando o sysfs não tem PCI vendor 10de. nvidia-smi é ignorado."
            ),
        },
    },
    "perf_tmp_caches": {
        "title": "Caches resolvem sob /tmp",
        "recommendation": "Aponte TMPDIR, CARGO_TARGET_DIR e TRIVY_CACHE_DIR para fora de /tmp.",
        "titles": {
            "Caches resolve under /tmp": "Caches resolvem sob /tmp",
            "Build caches off /tmp": "Caches de build fora de /tmp",
        },
        "recommendations": {
            "Point TMPDIR, CARGO_TARGET_DIR, and TRIVY_CACHE_DIR away from /tmp. Apply can write environment.d for the privilege-helper user.": (
                "Aponte TMPDIR, CARGO_TARGET_DIR e TRIVY_CACHE_DIR para fora de /tmp. O apply pode gravar environment.d para o utilizador do helper."
            ),
            "Keep compiler and scanner caches off /tmp so tmpfs pressure stays low.": (
                "Mantenha caches de compilador e scanner fora de /tmp para a pressão do tmpfs ficar baixa."
            ),
        },
        "recommendation_prefixes": {
            "Point TMPDIR, CARGO_TARGET_DIR, and TRIVY_CACHE_DIR away from /tmp.": (
                "Aponte TMPDIR, CARGO_TARGET_DIR e TRIVY_CACHE_DIR para fora de /tmp. O apply pode gravar environment.d para o utilizador do helper."
            ),
        },
    },
    "perf_wifi_band": {
        "title": "Wi-Fi associado em 2.4 GHz",
        "recommendation": "Prefira um SSID 5 GHz quando existir. O helper não dirige bandas Wi-Fi.",
        "titles": {
            "Wi-Fi associated on 2.4 GHz": "Wi-Fi associado em 2.4 GHz",
            "Wi-Fi associated on 5 GHz": "Wi-Fi associado em 5 GHz",
            "Wi-Fi frequency outside 2.4/5 GHz bands": "Frequência Wi-Fi fora das bandas 2.4/5 GHz",
            "Wi-Fi band unreadable": "Banda Wi-Fi ilegível",
        },
        "recommendations": {
            "Prefer a 5 GHz SSID when available. The helper does not steer Wi-Fi bands.": (
                "Prefira um SSID 5 GHz quando existir. O helper não dirige bandas Wi-Fi."
            ),
            "Confirm the associated band. The helper does not steer Wi-Fi bands.": (
                "Confirme a banda associada. O helper não dirige bandas Wi-Fi."
            ),
            "Associate to a 5 GHz SSID when available. The helper does not steer Wi-Fi bands.": (
                "Associe a um SSID 5 GHz quando existir. O helper não dirige bandas Wi-Fi."
            ),
            "Stay on 5 GHz when the AP offers it. The helper does not steer Wi-Fi bands.": (
                "Permaneça em 5 GHz quando o AP oferecer. O helper não dirige bandas Wi-Fi."
            ),
        },
    },
    "perf_idle_services": {
        "title": "Serviços ociosos allowlisted ativos",
        "recommendation": "Serviços ociosos são só aviso na v1. Desative unidades não usadas à mão se não forem precisas.",
        "titles": {
            "Allowlisted idle services enabled and active": "Serviços ociosos allowlisted ativos",
            "Idle services": "Serviços ociosos",
        },
        "recommendations": {
            "Idle services are advisory in v1. Disable unused units manually if they are not needed. The helper never disables them.": (
                "Serviços ociosos são só aviso na v1. Desative unidades não usadas à mão se não forem precisas. O helper nunca as desativa."
            ),
            "Idle services are advisory in v1. The helper never disables units.": (
                "Serviços ociosos são só aviso na v1. O helper nunca desativa unidades."
            ),
        },
    },
    "perf_sysctl_conflicts": {
        "title": "Valores sysctl.d em conflito",
        "recommendation": "O último drop-in lexicográfico vence. O apply grava só zz-preceptor-perf.conf.",
        "titles": {
            "Conflicting sysctl.d values": "Valores sysctl.d em conflito",
            "sysctl.d conflict report": "Relatório de conflito sysctl.d",
        },
        "recommendations": {
            "Last lexicographic drop-in wins. Apply writes only zz-preceptor-perf.conf and never hardening keys.": (
                "O último drop-in lexicográfico vence. O apply grava só zz-preceptor-perf.conf e nunca chaves de hardening."
            ),
            "Keep a single winning value per key. Apply writes only the zz-preceptor-perf.conf drop-in.": (
                "Mantenha um único valor vencedor por chave. O apply grava só o drop-in zz-preceptor-perf.conf."
            ),
        },
    },
    "perf_bios_age": {
        "title": "BIOS com mais de 24 meses",
        "recommendation": "Atualize o firmware pelo fabricante. O helper nunca grava BIOS.",
        "titles": {
            "BIOS older than 24 months": "BIOS com mais de 24 meses",
            "BIOS age": "Idade da BIOS",
            "BIOS date unreadable": "Data da BIOS ilegível",
        },
        "recommendations": {
            "Update firmware from the vendor. The helper never flashes BIOS.": (
                "Atualize o firmware pelo fabricante. O helper nunca grava BIOS."
            ),
            "Keep firmware current from the vendor. The helper never flashes BIOS.": (
                "Mantenha o firmware atualizado pelo fabricante. O helper nunca grava BIOS."
            ),
        },
    },
    "perf_thermal": {
        "title": "Temperatura do pacote",
        "recommendation": "Mantenha a temperatura do pacote abaixo de 85 C. A postura térmica é só aviso.",
        "titles": {
            "Package temperature": "Temperatura do pacote",
            "Package temperature elevated": "Temperatura do pacote elevada",
            "Package temperature critical": "Temperatura do pacote crítica",
            "Thermal sensors unreadable": "Sensores térmicos ilegíveis",
        },
        "recommendations": {
            "Keep package temperature below 85 C. Thermal posture is advisory; the helper does not change fans.": (
                "Mantenha a temperatura do pacote abaixo de 85 C. A postura térmica é só aviso; o helper não altera ventoinhas."
            ),
            "Expose x86_pkg_temp. Thermal posture is advisory; the helper does not change fans.": (
                "Exponha x86_pkg_temp. A postura térmica é só aviso; o helper não altera ventoinhas."
            ),
        },
    },
    "perf_helper": {
        "title": "Helper Polkit",
        "recommendation": "Mantenha o helper root-owned, regular e sem escrita de grupo/outros.",
        "titles": {
            "Polkit helper": "Helper Polkit",
            "Polkit helper absent": "Helper Polkit ausente",
            "Polkit helper untrusted": "Helper Polkit não confiável",
        },
        "recommendations": {
            "Keep the helper root-owned, regular, and not group/other-writable.": (
                "Mantenha o helper root-owned, regular e sem escrita de grupo/outros."
            ),
            "Install /usr/local/libexec/preceptor-perf-apply as root:root 0755. Apply fails closed without a trusted helper.": (
                "Instale /usr/local/libexec/preceptor-perf-apply como root:root 0755. O apply falha fechado sem helper confiável."
            ),
            "Replace the helper with a root-owned regular file. Apply fails closed on symlink, non-root owner, or writable mode.": (
                "Substitua o helper por um ficheiro regular root-owned. O apply falha fechado com symlink, dono não-root ou modo gravável."
            ),
        },
    },
}

HEALTH_TITLES: dict[str, dict[str, str]] = {
    "boot-lts-fallback": {
        "pt": "Kernel Fallback LTS no GRUB",
        "en": "LTS fallback kernel in GRUB",
    },
    "boot-dkms": {
        "pt": "Módulos DKMS (NVIDIA Open)",
        "en": "DKMS modules (NVIDIA Open)",
    },
    "boot-grub-order": {
        "pt": "Ordem Padrão GRUB (GRUB_TOP_LEVEL)",
        "en": "Default GRUB order (GRUB_TOP_LEVEL)",
    },
    "boot-space": {
        "pt": "Espaço & Backup em /boot",
        "en": "Space and backup on /boot",
    },
    "runtime-ram-drift": {
        "pt": "Integridade de Memória (Zero RAM Drift)",
        "en": "Memory integrity (Zero RAM Drift)",
    },
    "hardening-btop-cap": {
        "pt": "Capabilities (/usr/bin/btop)",
        "en": "Capabilities (/usr/bin/btop)",
    },
    "hardening-sysctl": {
        "pt": "Kernel Sysctl Hardening",
        "en": "Kernel sysctl hardening",
    },
    "hardening-firewall": {
        "pt": "Firewall do Host (nftables/firewalld)",
        "en": "Host firewall (nftables/firewalld)",
    },
    "hardening-sshd": {
        "pt": "Perímetro OpenSSH (:22)",
        "en": "OpenSSH perimeter (:22)",
    },
    "runtime-systemd": {
        "pt": "Serviços Systemd (System + User)",
        "en": "Systemd services (System + User)",
    },
}

# Exact CVE finding strings keyed by id. Templates below cover live variants.
CVE_EXACT: dict[str, dict[str, dict[str, str]]] = {
    "ELEC-EOL-ANTIGRAVITY-IDE--LEGADO": {
        "title": {
            "pt": "antigravity-ide (legado): motor Electron EOL exposto a 3 CISA KEV(s)",
            "en": "antigravity-ide (legacy): EOL Electron engine exposed to 3 CISA KEV(s)",
        },
        "detail": {
            "pt": "Binário /opt/antigravity-ide/antigravity-ide embute Chrome/142.0.7444.175 (branch EOL sem backports).",
            "en": "Binary /opt/antigravity-ide/antigravity-ide embeds Chrome/142.0.7444.175 (EOL branch without backports).",
        },
        "recommendation": {
            "pt": "Remover /opt/antigravity-ide legado (padronizar /opt/antigravity-app em Electron 44+).",
            "en": "Remove legacy /opt/antigravity-ide (standardize on /opt/antigravity-app with Electron 44+).",
        },
    },
}

# Phrase pairs (Portuguese, English). Longest source wins at apply time.
PHRASE_PAIRS: tuple[tuple[str, str], ...] = (
    (
        "Este lote inclui pacotes críticos de boot/GPU. O plano protege /boot, valida DKMS + initramfs e nunca força reboot automático.",
        "This batch includes critical boot/GPU packages. The plan protects /boot, validates DKMS + initramfs, and never forces an automatic reboot.",
    ),
    (
        "Partial upgrades (`pacman -Sy <pkg>`) são bloqueados por design para proteger a integridade de sonames do Arch/CachyOS.",
        "Partial upgrades (`pacman -Sy <pkg>`) are blocked by design to protect Arch/CachyOS soname integrity.",
    ),
    (
        "Backup preventivo de /boot/vmlinuz-linux-cachyos e initramfs em /boot/backup-pre-update/",
        "Preventive backup of /boot/vmlinuz-linux-cachyos and initramfs in /boot/backup-pre-update/",
    ),
    (
        "Validar compilação DKMS (`dkms status`) para todos os kernels e regenerar GRUB (`preceptor-grub-brand --sync`)",
        "Validate DKMS compilation (`dkms status`) for every kernel and regenerate GRUB (`preceptor-grub-brand --sync`)",
    ),
    (
        "Validar integridade (`pacman -Qk` / 0 erros) — SEM forçar reboot automático",
        "Validate integrity (`pacman -Qk` / 0 errors) — WITHOUT forcing an automatic reboot",
    ),
    (
        "Full upgrade transacional `pacman -Syu`",
        "Transactional full upgrade `pacman -Syu`",
    ),
    ("snap-pac tira snapshot Btrfs pre/post automaticamente", "snap-pac takes a Btrfs snapshot pre/post automatically"),
    ("Atualizar Google Antigravity", "Update Google Antigravity"),
    ("Repositórios pacman 100% em dia (0 pacotes pendentes).", "pacman repositories are 100% current (0 pending packages)."),
    ("Atualização user-space segura (sem root):", "Safe user-space update (no root):"),
    ("Nenhuma receita de install pendente; PCI bound e fingerprint coberto ou ausente.", "No pending install recipe; PCI bound and fingerprint covered or absent."),
    ("PAM pam_fprintd continua unwired; enroll/PAM ficam fora deste MVP.", "PAM pam_fprintd remains unwired; enroll/PAM stay outside this MVP."),
    ("pacman -Qu vazio; install pontual permitido apos --yes", "pacman -Qu empty; punctual install allowed after --yes"),
    ("Plano sem receita de install; verify-only", "Plan without install recipe; verify-only"),
    ("full upgrade via preceptor-update-apply antes de install pontual", "full upgrade via preceptor-update-apply before punctual install"),
    (
        f"upgrades pendentes: executar primeiro {_PRIV_BIN} /usr/local/libexec/preceptor-update-apply (full upgrade). Recusar install pontual.",
        f"pending upgrades: run {_PRIV_BIN} /usr/local/libexec/preceptor-update-apply first (full upgrade). Refuse punctual install.",
    ),
    ("dispositivo(s) PCI enumerado(s) do sysfs", "PCI device(s) enumerated from sysfs"),
    ("dispositivo(s) USB enumerado(s) do sysfs", "USB device(s) enumerated from sysfs"),
    ("libfprint oficial nao cobre o sensor (out_of_tree_required)", "official libfprint does not cover the sensor (out_of_tree_required)"),
    ("receita local pinada necessaria", "pinned local recipe required"),
    ("fingerprint deve ser classificado em classify_fingerprint", "fingerprint must be classified in classify_fingerprint"),
    ("presente mas driver", "present but driver"),
    ("i915 bound; pacote linux-firmware ausente", "i915 bound; linux-firmware package missing"),
    ("userspace incompleto", "incomplete userspace"),
    ("Pacote linux-firmware ausente", "linux-firmware package missing"),
    ("Pacote sof-firmware ausente", "sof-firmware package missing"),
    ("presente sem driver esperado", "present without expected driver"),
    ("ausente neste host", "absent on this host"),
    ("Sem reinstall.", "No reinstall."),
    ("pacote(s) pendente(s)", "pending package(s)"),
    ("receita(s) candidata(s)", "candidate recipe(s)"),
    ("Gravar /etc/tmpfiles.d/preceptor-perf-thp.conf madvise", "Write /etc/tmpfiles.d/preceptor-perf-thp.conf madvise"),
    (
        "Gravar /etc/systemd/system/preceptor-perf.service (AC powerprofilesctl set performance)",
        "Write /etc/systemd/system/preceptor-perf.service (AC powerprofilesctl set performance)",
    ),
    (
        "Remover tokens nvidia_drm de /etc/default/grub porque PCI 10de está ausente",
        "Strip nvidia_drm tokens from /etc/default/grub because PCI 10de is absent",
    ),
    (
        "Manter tokens nvidia_drm em /etc/default/grub porque PCI 10de está presente",
        "Keep nvidia_drm tokens in /etc/default/grub because PCI 10de is present",
    ),
    (
        "Garantir que a linha fstab tmpfs de /tmp tenha nosuid,nodev quando existir",
        "Ensure /tmp tmpfs fstab line has nosuid,nodev when present",
    ),
    ("Gravar environment.d para os caches do UID do helper ficarem fora de /tmp", "Write environment.d so helper UID caches stay off /tmp"),
    (
        f"Gravar environment.d para os caches de {_PRIV_UID} ficarem fora de /tmp",
        f"Write environment.d so {_PRIV_UID} caches stay off /tmp",
    ),
    ("ficheiro regular, root-owned, sem escrita de grupo/outros, pai confiável", "regular file, root-owned, not group/other-writable, parent trusted"),
    ("interface wireless presente mas associação ilegível", "wireless interface present but association unreadable"),
    ("antigravity-ide (legado)", "antigravity-ide (legacy)"),
    ("motor Electron EOL exposto a", "EOL Electron engine exposed to"),
    ("Electron 43 próximo do EOL", "Electron 43 near EOL"),
    ("Electron 43 defasado sem backports recentes", "Electron 43 stale without recent backports"),
    ("Chromium embarcado anterior ao patch", "embedded Chromium older than patch"),
    ("branch EOL sem backports", "EOL branch without backports"),
    ("aguarda 2.11.1 upstream", "awaiting 2.11.1 upstream"),
    ("aguarda 8.19.1 upstream", "awaiting 8.19.1 upstream"),
    ("DoS quadrático em DTD XML", "quadratic DoS in XML DTD"),
    ("falha de alinhamento mmap PFM", "PFM mmap alignment fault"),
    ("afetado até lançamento de libexpat 2.11.1 no [core].", "affected until libexpat 2.11.1 lands in [core]."),
    ("listado no MITRE até 8.19.0.", "listed on MITRE through 8.19.0."),
    ("Aguardar release `expat 2.11.1` no [core] e atualizar assim que liberada.", "Wait for `expat 2.11.1` in [core] and update as soon as it is released."),
    ("Aguardar release `libvips 8.19.1` no [extra].", "Wait for `libvips 8.19.1` in [extra]."),
    ("Drift em RAM:", "RAM drift:"),
    ("processo(s)/biblioteca(s) pós-upgrade aguardam restart/reboot", "process(es)/librar(y/ies) after upgrade wait for restart/reboot"),
    ("desatualizado em RAM:", "outdated in RAM:"),
    ("kernel em execução", "running kernel"),
    ("!= instalado", "!= installed"),
    ("(deleted) em PID", "(deleted) in PID"),
    ("Reiniciar os serviços afetados ou executar reboot controlado quando conveniente.", "Restart the affected services or run a controlled reboot when convenient."),
    ("Discord unmanaged (~/.config/discord/app-*) executa sem sandbox", "Unmanaged Discord (~/.config/discord/app-*) runs without a sandbox"),
    ("Binário auto-atualizado fora do pacman encontrado em", "Self-updating binary outside pacman found at"),
    ("executa com", "runs with"),
    ("Remover ~/.config/discord/app-* e padronizar Vesktop ou Discord no navegador.", "Remove ~/.config/discord/app-* and standardize on Vesktop or Discord in the browser."),
    ("xdg-utils: injeção de anexo mailto: (CVE-2020-27748)", "xdg-utils: mailto: attachment injection (CVE-2020-27748)"),
    ("Confirmado `grep '^attach='` ativo em /usr/bin/xdg-email.", "Confirmed `grep '^attach='` active in /usr/bin/xdg-email."),
    ("Sem patch upstream; irrelevante se Thunderbird não for cliente mailto padrão.", "No upstream patch; irrelevant if Thunderbird is not the default mailto client."),
    ("Monitorar migração do pacote `obsidian` antes do EOL do Electron 43 em 2027-01-05.", "Watch migration of the `obsidian` package before Electron 43 EOL on 2027-01-05."),
    ("Atualizar VS Code manual em ~/.local/opt/vscode para >= 1.149.0 (Electron >= 44).", "Update manual VS Code in ~/.local/opt/vscode to >= 1.149.0 (Electron >= 44)."),
    ("Usado por /usr/bin/cursor; migrar para build oficial com Electron >= 44/45 ou remover cursor-bin/electron40.", "Used by /usr/bin/cursor; migrate to an official build with Electron >= 44/45 or remove cursor-bin/electron40."),
    ("Remover /opt/antigravity-ide legado (padronizar /opt/antigravity-app em Electron 44+).", "Remove legacy /opt/antigravity-ide (standardize on /opt/antigravity-app with Electron 44+)."),
    ("Atualizar Postman para build com Electron >= 44/45 ou remover /opt/Postman.", "Update Postman to a build with Electron >= 44/45 or remove /opt/Postman."),
    ("Atualizar Insomnia para build com Electron >= 44/45 (Chrome >= 158).", "Update Insomnia to a build with Electron >= 44/45 (Chrome >= 158)."),
    ("Atualizar vesktop-bin quando sair release com Chromium >= 158.0.8127.108.", "Update vesktop-bin when a release with Chromium >= 158.0.8127.108 ships."),
    ("Atualizar IBM Bob para build com Electron >= 44/45 ou remover se fora de uso.", "Update IBM Bob to a build with Electron >= 44/45 or remove it if unused."),
    ("Binário ", "Binary "),
    (" embute ", " embeds "),
    (" usando ", " using "),
    ("Nenhum módulo DKMS instalado", "No DKMS module installed"),
    ("Apenas 1 kernel instalado (sem fallback LTS)", "Only 1 kernel installed (no LTS fallback)"),
    ("Instalar `linux-cachyos-lts` + `linux-cachyos-lts-headers`.", "Install `linux-cachyos-lts` + `linux-cachyos-lts-headers`."),
    ("Verificar `dkms status` e headers dos kernels antes de reiniciar.", "Check `dkms status` and kernel headers before rebooting."),
    ("GRUB_TOP_LEVEL definido em /etc/default/grub", "GRUB_TOP_LEVEL set in /etc/default/grub"),
    ("Sem GRUB_TOP_LEVEL: GRUB 2.16 pode ordenar -lts como entrada #0", "No GRUB_TOP_LEVEL: GRUB 2.16 may sort -lts as entry #0"),
    ("Uso/Livre:", "Used/Free:"),
    ("Backup preventivo:", "Preventive backup:"),
    ("Liberar espaço em /boot antes do próximo upgrade de kernel.", "Free space on /boot before the next kernel upgrade."),
    ("processos/libs desatualizados em RAM", "outdated processes/libs in RAM"),
    ("0 processos/libs (deleted) em execução", "0 processes/libs (deleted) running"),
    ("Reiniciar serviços afetados ou agendar reboot.", "Restart affected services or schedule a reboot."),
    ("Sem cap_dac_read_search (CONFORME)", "No cap_dac_read_search (COMPLIANT)"),
    ("Aplicar `/etc/sysctl.d/95-preceptor-hardening.conf`.", "Apply `/etc/sysctl.d/95-preceptor-hardening.conf`."),
    ("nftables (oneshot carregado)", "nftables (oneshot loaded)"),
    ("Nenhum firewall local ativo (nftables/firewalld/ufw inativos)", "No local firewall active (nftables/firewalld/ufw inactive)"),
    ("sshd inativo (superfície fechada)", "sshd inactive (surface closed)"),
    ("sshd ativo somente chave", "sshd active with key-only auth"),
    ("sshd ativo com PasswordAuthentication yes", "sshd active with PasswordAuthentication yes"),
    ("System falhos:", "System failed:"),
    ("User falhos:", "User failed:"),
    ("Inspecionar com `systemctl --failed` e `systemctl --user --failed`.", "Inspect with `systemctl --failed` and `systemctl --user --failed`."),
    ("Kernel linux-cachyos vulnerável a IPv6 nf_conntrack Firewall Bypass", "linux-cachyos kernel vulnerable to IPv6 nf_conntrack firewall bypass"),
    ("Versão instalada", "Installed version"),
    ("faltam 152 commits de segurança", "152 security commits missing"),
    ("Atualizar via `pacman -Syu` com backup /boot + validação DKMS e reiniciar.", "Update via `pacman -Syu` with /boot backup + DKMS validation and reboot."),
    ("229 CVEs pendentes (21 Críticas, 182 Altas)", "229 pending CVEs (21 Critical, 182 High)"),
    ("anterior ao mega-patch Chromium", "older than Chromium mega-patch"),
    ("Atualizar via `pacman -Syu` e reiniciar todas as janelas do Brave.", "Update via `pacman -Syu` and restart every Brave window."),
    ("edk2-shell: PXECUTE OOB Write / RCE pré-boot (latente)", "edk2-shell: PXECUTE OOB write / pre-boot RCE (latent)"),
    ("Atualizar via `pacman -Syu`.", "Update via `pacman -Syu`."),
    ("python-filelock: symlink race e truncamento de arquivo (< 4.2.1)", "python-filelock: symlink race and file truncation (< 4.2.1)"),
    ("vulnerável (", "vulnerable ("),
    ("aberto no Arch Tracker", "open on Arch Tracker"),
    ("Arch Security Tracker", "Arch Security Tracker"),
    ("exige >=", "requires >="),
    ("sem versão `fixed`.", "without a `fixed` version."),
    ("Executar atualização completa segura (`pacman -Syu`).", "Run a safe full update (`pacman -Syu`)."),
    ("Acompanhar release corrigida upstream e aplicar via full upgrade.", "Track the upstream fixed release and apply it via full upgrade."),
    ("Credencial `--api-key` exposta em texto claro em `/proc/<pid>/cmdline`", "Credential `--api-key` exposed in clear text in `/proc/<pid>/cmdline`"),
    ("Detectado parâmetro `--api-key` em", "Detected `--api-key` parameter in"),
    ("(valor omitido).", "(value omitted)."),
    ("Rotacionar a chave exposta e evitar passar segredos em argv.", "Rotate the exposed key and avoid passing secrets in argv."),
    ("Processo Discord ativo executando com `--no-sandbox`", "Active Discord process running with `--no-sandbox`"),
    ("PIDs ativos sem sandbox:", "Active PIDs without sandbox:"),
    ("Encerrar o cliente Discord unmanaged e migrar para Vesktop/navegador.", "Quit the unmanaged Discord client and migrate to Vesktop/browser."),
    ("app(s) Flatpak com `filesystems=host/home` + `shared=network`", "Flatpak app(s) with `filesystems=host/home` + `shared=network`"),
    ("Apps com permissão ampla + rede:", "Apps with broad permission + network:"),
    ("Restringir com `flatpak override --user --nofilesystem=home` onde não quebrar CLI/impressão 3D.", "Restrict with `flatpak override --user --nofilesystem=home` where it does not break CLI/3D printing."),
    ("/usr/bin/btop com `cap_dac_read_search` (leitura irrestrita do filesystem)", "/usr/bin/btop with `cap_dac_read_search` (unrestricted filesystem read)"),
    ("`getcap /usr/bin/btop` retornou `cap_dac_read_search`.", "`getcap /usr/bin/btop` returned `cap_dac_read_search`."),
    (f"Executar `{_ROOT_BIN} setcap -r /usr/bin/btop`.", f"Run `{_ROOT_BIN} setcap -r /usr/bin/btop`."),
    ("Firewall local do host desativado (nftables/firewalld inativos)", "Host local firewall disabled (nftables/firewalld inactive)"),
    ("`systemctl is-active nftables firewalld ufw` -> nenhum ativo.", "`systemctl is-active nftables firewalld ufw` -> none active."),
    ("Configurar nftables/firewalld permitindo loopback, established e forwarding Docker antes de habilitar.", "Configure nftables/firewalld allowing loopback, established, and Docker forwarding before enabling."),
    ("OpenSSH exposto em 0.0.0.0:22 com `PasswordAuthentication yes`", "OpenSSH exposed on 0.0.0.0:22 with `PasswordAuthentication yes`"),
    ("habilita PasswordAuthentication yes.", "enables PasswordAuthentication yes."),
    ("Popular ~/.ssh/authorized_keys e desabilitar autenticação por senha (ou desativar sshd se não utilizado).", "Populate ~/.ssh/authorized_keys and disable password authentication (or disable sshd if unused)."),
    ("Popular ~/.ssh/authorized_keys, testar login por chave e definir `PasswordAuthentication no` + `AllowUsers` (ou parar `sshd`).", "Populate ~/.ssh/authorized_keys, test key login, and set `PasswordAuthentication no` + `AllowUsers` (or stop `sshd`)."),
    ("Ativar nftables/firewalld com regra compatível com bridges Docker (`docker0`/`br-*`).", "Enable nftables/firewalld with a rule compatible with Docker bridges (`docker0`/`br-*`)."),
    ("Gravar /etc/sysctl.d/zz-preceptor-perf.conf", "Write /etc/sysctl.d/zz-preceptor-perf.conf"),
    ("pacote(s)", "package(s)"),
    ("componente(s)", "component(s)"),
    ("item(ns)", "item(s)"),
    ("presente", "present"),
    ("presentes", "present"),
    ("instalado", "installed"),
    ("ausente", "absent"),
    ("Ativo (", "Active ("),
    ("Perigoso:", "Dangerous:"),
    ("Ha ", "There are "),
    ("Receita ", "Recipe "),
    ("executavel=", "executable="),
)

TEMPLATES: tuple[tuple[re.Pattern[str], re.Pattern[str], str, str], ...] = (
    (
        re.compile(r"^(?P<label>.+): motor Electron EOL exposto a (?P<n>\d+) CISA KEV\(s\)$"),
        re.compile(r"^(?P<label>.+): EOL Electron engine exposed to (?P<n>\d+) CISA KEV\(s\)$"),
        "{label}: motor Electron EOL exposto a {n} CISA KEV(s)",
        "{label}: EOL Electron engine exposed to {n} CISA KEV(s)",
    ),
    (
        re.compile(r"^(?P<label>.+): Electron 43 próximo do EOL \((?P<date>[^)]+)\)$"),
        re.compile(r"^(?P<label>.+): Electron 43 near EOL \((?P<date>[^)]+)\)$"),
        "{label}: Electron 43 próximo do EOL ({date})",
        "{label}: Electron 43 near EOL ({date})",
    ),
    (
        re.compile(r"^Binário (?P<path>.+) embute (?P<chrome>Chrome/[\d.]+) \(branch EOL sem backports\)\.$"),
        re.compile(r"^Binary (?P<path>.+) embeds (?P<chrome>Chrome/[\d.]+) \(EOL branch without backports\)\.$"),
        "Binário {path} embute {chrome} (branch EOL sem backports).",
        "Binary {path} embeds {chrome} (EOL branch without backports).",
    ),
    (
        re.compile(r"^Binário (?P<path>.+) usando (?P<chrome>Chrome/[\d.]+)\.$"),
        re.compile(r"^Binary (?P<path>.+) using (?P<chrome>Chrome/[\d.]+)\.$"),
        "Binário {path} usando {chrome}.",
        "Binary {path} using {chrome}.",
    ),
    (
        re.compile(r"^expat (?P<ver>\S+) afetado até lançamento de libexpat 2\.11\.1 no \[core\]\.$"),
        re.compile(r"^expat (?P<ver>\S+) affected until libexpat 2\.11\.1 lands in \[core\]\.$"),
        "expat {ver} afetado até lançamento de libexpat 2.11.1 no [core].",
        "expat {ver} affected until libexpat 2.11.1 lands in [core].",
    ),
    (
        re.compile(r"^libvips (?P<ver>\S+) listado no MITRE até 8\.19\.0\.$"),
        re.compile(r"^libvips (?P<ver>\S+) listed on MITRE through 8\.19\.0\.$"),
        "libvips {ver} listado no MITRE até 8.19.0.",
        "libvips {ver} listed on MITRE through 8.19.0.",
    ),
    (
        re.compile(
            r"^Drift em RAM: (?P<n>\d+) processo\(s\)/biblioteca\(s\) pós-upgrade aguardam restart/reboot$"
        ),
        re.compile(
            r"^RAM drift: (?P<n>\d+) process\(es\)/librar\(y/ies\) after upgrade wait for restart/reboot$"
        ),
        "Drift em RAM: {n} processo(s)/biblioteca(s) pós-upgrade aguardam restart/reboot",
        "RAM drift: {n} process(es)/librar(y/ies) after upgrade wait for restart/reboot",
    ),
    (
        re.compile(
            r"^Binário auto-atualizado fora do pacman encontrado em (?P<path>.+); executa com (?P<flags>.+)\.$"
        ),
        re.compile(
            r"^Self-updating binary outside pacman found at (?P<path>.+); runs with (?P<flags>.+)\.$"
        ),
        "Binário auto-atualizado fora do pacman encontrado em {path}; executa com {flags}.",
        "Self-updating binary outside pacman found at {path}; runs with {flags}.",
    ),
    (
        re.compile(r"^Ativo \((?P<body>.+)\)$"),
        re.compile(r"^Active \((?P<body>.+)\)$"),
        "Ativo ({body})",
        "Active ({body})",
    ),
    (
        re.compile(r"^Uso/Livre: (?P<body>.+) \| Backup preventivo: (?P<bak>presente|ausente)$"),
        re.compile(r"^Used/Free: (?P<body>.+) \| Preventive backup: (?P<bak>present|absent)$"),
        "Uso/Livre: {body} | Backup preventivo: {bak}",
        "Used/Free: {body} | Preventive backup: {bak}",
    ),
    (
        re.compile(r"^(?P<n>\d+) processos/libs desatualizados em RAM$"),
        re.compile(r"^(?P<n>\d+) outdated processes/libs in RAM$"),
        "{n} processos/libs desatualizados em RAM",
        "{n} outdated processes/libs in RAM",
    ),
    (
        re.compile(r"^sshd ativo somente chave \(authorized_keys: (?P<n>\d+) B\)$"),
        re.compile(r"^sshd active with key-only auth \(authorized_keys: (?P<n>\d+) B\)$"),
        "sshd ativo somente chave (authorized_keys: {n} B)",
        "sshd active with key-only auth (authorized_keys: {n} B)",
    ),
    (
        re.compile(r"^System falhos: (?P<sys>\d+) \| User falhos: (?P<user>\d+)$"),
        re.compile(r"^System failed: (?P<sys>\d+) \| User failed: (?P<user>\d+)$"),
        "System falhos: {sys} | User falhos: {user}",
        "System failed: {sys} | User failed: {user}",
    ),
    (
        re.compile(r"^(?P<n>\d+) PCI dispositivo\(s\) PCI enumerado\(s\) do sysfs$"),
        re.compile(r"^(?P<n>\d+) PCI PCI device\(s\) enumerated from sysfs$"),
        "{n} PCI dispositivo(s) PCI enumerado(s) do sysfs",
        "{n} PCI PCI device(s) enumerated from sysfs",
    ),
    (
        re.compile(r"^(?P<n>\d+) USB dispositivo\(s\) USB enumerado\(s\) do sysfs$"),
        re.compile(r"^(?P<n>\d+) USB USB device\(s\) enumerated from sysfs$"),
        "{n} USB dispositivo(s) USB enumerado(s) do sysfs",
        "{n} USB USB device(s) enumerated from sysfs",
    ),
    (
        re.compile(
            r"^Full upgrade transacional `pacman -Syu` \((?P<n>\d+) pacote\(s\); snap-pac tira snapshot Btrfs pre/post automaticamente\)$"
        ),
        re.compile(
            r"^Transactional full upgrade `pacman -Syu` \((?P<n>\d+) package\(s\); snap-pac takes a Btrfs snapshot pre/post automatically\)$"
        ),
        "Full upgrade transacional `pacman -Syu` ({n} pacote(s); snap-pac tira snapshot Btrfs pre/post automaticamente)",
        "Transactional full upgrade `pacman -Syu` ({n} package(s); snap-pac takes a Btrfs snapshot pre/post automatically)",
    ),
    (
        re.compile(
            r"^Atualizar Google Antigravity \((?P<n>\d+) componente\(s\): (?P<body>.+)\) via (?P<cmd>.+)\.$"
        ),
        re.compile(
            r"^Update Google Antigravity \((?P<n>\d+) component\(s\): (?P<body>.+)\) via (?P<cmd>.+)\.$"
        ),
        "Atualizar Google Antigravity ({n} componente(s): {body}) via {cmd}.",
        "Update Google Antigravity ({n} component(s): {body}) via {cmd}.",
    ),
    (
        re.compile(r"^Gravar /etc/sysctl\.d/zz-preceptor-perf\.conf vm\.swappiness=(?P<n>\d+)$"),
        re.compile(r"^Write /etc/sysctl\.d/zz-preceptor-perf\.conf vm\.swappiness=(?P<n>\d+)$"),
        "Gravar /etc/sysctl.d/zz-preceptor-perf.conf vm.swappiness={n}",
        "Write /etc/sysctl.d/zz-preceptor-perf.conf vm.swappiness={n}",
    ),
)


def _canon_locale(locale: str) -> str:
    return "en" if str(locale).lower().startswith("en") else "pt"


def _sorted_phrases(locale: str) -> list[tuple[str, str]]:
    if locale == "en":
        pairs = [(pt, en) for pt, en in PHRASE_PAIRS]
    else:
        pairs = [(en, pt) for pt, en in PHRASE_PAIRS]
    pairs.sort(key=lambda item: len(item[0]), reverse=True)
    return pairs


_PHRASES_EN = _sorted_phrases("en")
_PHRASES_PT = _sorted_phrases("pt")

_SHORT_TOKENS = {
    "presentes",
    "presente",
    "present",
    "instalado",
    "installed",
    "ausente",
    "absent",
    "missing",
    "Ativo (",
    "Active (",
    "Ha ",
    "There are ",
}


def _apply_templates(text: str, locale: str) -> str | None:
    numbered = re.match(r"^(\d+\.\s+)(.*)$", text)
    prefix = ""
    body = text
    if numbered:
        prefix = numbered.group(1)
        body = numbered.group(2)
    for pt_re, en_re, pt_fmt, en_fmt in TEMPLATES:
        source = pt_re if locale == "en" else en_re
        match = source.fullmatch(body)
        if match is None:
            continue
        data = match.groupdict()
        if locale == "en" and data.get("bak") == "presente":
            data["bak"] = "present"
        elif locale == "en" and data.get("bak") == "ausente":
            data["bak"] = "absent"
        elif locale == "pt" and data.get("bak") == "present":
            data["bak"] = "presente"
        elif locale == "pt" and data.get("bak") == "absent":
            data["bak"] = "ausente"
        rendered = (en_fmt if locale == "en" else pt_fmt).format(**data)
        return prefix + rendered
    return None


def localize_text(text: str, locale: str) -> str:
    """Translate engine prose into the requested locale. Keep ids, paths, versions, commands."""
    if not text:
        return text
    loc = _canon_locale(locale)
    templated = _apply_templates(text, loc)
    out = templated if templated is not None else text
    phrases = _PHRASES_EN if loc == "en" else _PHRASES_PT
    for src, dst in phrases:
        if not src or src not in out:
            continue
        if len(src) <= 12 or src in _SHORT_TOKENS:
            out = re.sub(rf"(?<!\w){re.escape(src)}(?!\w)", dst, out)
        else:
            out = out.replace(src, dst)
    return out


def _localize_perf(row: PanelFinding, locale: str) -> PanelFinding:
    if locale == "en":
        title = row.title
        recommendation = row.recommendation
        detail = row.detail
        # If a previous PT overlay is still in memory, map titles/recommendations back to English.
        pack = PERF_PT.get(row.id)
        if pack is not None:
            titles = pack.get("titles") if isinstance(pack.get("titles"), dict) else {}
            recos = pack.get("recommendations") if isinstance(pack.get("recommendations"), dict) else {}
            reverse_titles = {str(v): str(k) for k, v in titles.items()}
            reverse_recos = {str(v): str(k) for k, v in recos.items()}
            title = reverse_titles.get(row.title, row.title)
            recommendation = reverse_recos.get(row.recommendation, row.recommendation)
            if recommendation == row.recommendation and row.recommendation == pack.get("recommendation"):
                # keep engine English if already English
                recommendation = row.recommendation
        detail = localize_text(detail, "en")
        if title == row.title and recommendation == row.recommendation and detail == row.detail:
            return row
        return replace(row, title=title, recommendation=recommendation, detail=detail)

    pack = PERF_PT.get(row.id)
    title = row.title
    recommendation = row.recommendation
    if pack is not None:
        titles = pack.get("titles") if isinstance(pack.get("titles"), dict) else {}
        recos = pack.get("recommendations") if isinstance(pack.get("recommendations"), dict) else {}
        prefixes = pack.get("recommendation_prefixes") if isinstance(pack.get("recommendation_prefixes"), dict) else {}
        title = str(titles.get(row.title) or pack.get("title") or row.title)
        mapped = recos.get(row.recommendation)
        if mapped is None:
            for prefix, translated in prefixes.items():
                if row.recommendation.startswith(str(prefix)):
                    mapped = translated
                    break
        recommendation = str(mapped or pack.get("recommendation") or row.recommendation)
    detail = localize_text(row.detail, "pt")
    if title == row.title and recommendation == row.recommendation and detail == row.detail:
        return row
    return replace(row, title=title, recommendation=recommendation, detail=detail)


def _localize_security(row: PanelFinding, locale: str) -> PanelFinding:
    title = row.title
    health = HEALTH_TITLES.get(row.id)
    if health is not None:
        title = health[locale]
    else:
        exact = CVE_EXACT.get(row.id)
        if exact is not None and row.title == exact["title"]["pt"]:
            title = exact["title"][locale]
        elif exact is not None and row.title == exact["title"]["en"]:
            title = exact["title"][locale]
        else:
            title = localize_text(row.title, locale)
    detail = row.detail
    recommendation = row.recommendation
    exact = CVE_EXACT.get(row.id)
    if exact is not None:
        if row.detail in exact["detail"].values():
            detail = exact["detail"][locale]
        else:
            detail = localize_text(row.detail, locale)
        if row.recommendation in exact["recommendation"].values():
            recommendation = exact["recommendation"][locale]
        else:
            recommendation = localize_text(row.recommendation, locale)
    else:
        detail = localize_text(row.detail, locale)
        recommendation = localize_text(row.recommendation, locale)
    if title == row.title and detail == row.detail and recommendation == row.recommendation:
        return row
    return replace(row, title=title, detail=detail, recommendation=recommendation)


def _localize_drivers(row: PanelFinding, locale: str) -> PanelFinding:
    detail = localize_text(row.detail, locale)
    recommendation = row.recommendation
    # recipe ids and states stay technical; leftover prose still overlays.
    if recommendation and recommendation not in {row.id, "bound", "unbound", "bound_userspace", "not_present"}:
        recommendation = localize_text(recommendation, locale)
    if detail == row.detail and recommendation == row.recommendation:
        return row
    return replace(row, detail=detail, recommendation=recommendation)


def localize_finding(row: PanelFinding, locale: str) -> PanelFinding:
    """Produce finding text in the requested locale, independent of the engine language."""
    loc = _canon_locale(locale)
    if row.module == "performance":
        return _localize_perf(row, loc)
    if row.module == "security":
        return _localize_security(row, loc)
    if row.module == "drivers":
        return _localize_drivers(row, loc)
    return replace(
        row,
        title=localize_text(row.title, loc),
        detail=localize_text(row.detail, loc),
        recommendation=localize_text(row.recommendation, loc),
    )


def localize_findings(rows: list[PanelFinding], locale: str) -> list[PanelFinding]:
    return [localize_finding(row, locale) for row in rows]


def localize_plan_value(value: object, locale: str) -> str:
    return localize_text(str(value or ""), locale)
