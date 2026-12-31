"""Display overlay for performance findings. CVE text stays with the engine."""

from __future__ import annotations

from dataclasses import replace

from preceptor_panel.model import PanelFinding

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


def localize_finding(row: PanelFinding, locale: str) -> PanelFinding:
    """Overlay PT titles/recommendations for performance. Leave CVE and unknown text untouched."""
    if locale != "pt" or row.module != "performance":
        return row
    pack = PERF_PT.get(row.id)
    if pack is None:
        return row
    titles = pack.get("titles") if isinstance(pack.get("titles"), dict) else {}
    recos = pack.get("recommendations") if isinstance(pack.get("recommendations"), dict) else {}
    prefixes = pack.get("recommendation_prefixes") if isinstance(pack.get("recommendation_prefixes"), dict) else {}
    title = str(titles.get(row.title) or pack.get("title") or row.title)
    recommendation = recos.get(row.recommendation)
    if recommendation is None:
        for prefix, translated in prefixes.items():
            if row.recommendation.startswith(str(prefix)):
                recommendation = translated
                break
    recommendation = str(recommendation or pack.get("recommendation") or row.recommendation)
    if title == row.title and recommendation == row.recommendation:
        return row
    return replace(row, title=title, recommendation=recommendation)


def localize_findings(rows: list[PanelFinding], locale: str) -> list[PanelFinding]:
    return [localize_finding(row, locale) for row in rows]
