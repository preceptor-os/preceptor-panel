"""English default, Portuguese toggle. Locale change redraws labels only."""

from __future__ import annotations

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "window_title": "Preceptor OS — Panel",
        "eyebrow": "PRECEPTOR OS  ·  HOST PANEL",
        "title": "Security, performance, and drivers on one host",
        "subtitle": "Read-only scans. Apply stays inside each engine confirm contract.",
        "nav_overview": "Overview",
        "nav_security": "Security",
        "nav_performance": "Performance",
        "nav_drivers": "Drivers",
        "locale_btn": "Português",
        "scan_all": "Scan all",
        "scan": "Scan",
        "lookup": "Lookup",
        "plan": "Plan",
        "apply": "Apply",
        "revert": "Revert",
        "open_security_center": "Open Security Center",
        "kpi_gate": "GATE",
        "kpi_fail": "FAIL",
        "kpi_warn": "WARN",
        "kpi_pass": "PASS",
        "kpi_critical": "CRITICAL",
        "kpi_kev": "KEV",
        "kpi_findings": "FINDINGS",
        "kpi_wait": "—",
        "col_module": "Module",
        "col_status": "Status",
        "col_severity": "Severity",
        "col_id": "Id",
        "col_title": "Title",
        "col_detail": "Detail",
        "col_reco": "Recommendation",
        "filter_status": "Status",
        "filter_all": "All",
        "search_ph": "Filter by id, title, evidence, recipe...",
        "detail_ph": "Select a row to inspect evidence and recommendation.",
        "no_match": "No row matches the current filter.",
        "overview_table": "Normalized findings from the last successful scan of each module",
        "security_table": "CVE findings and health checks",
        "perf_table": "Performance checks",
        "drivers_table": "Driver inventory findings",
        "update_plan": "CVE update plan",
        "perf_plan": "Performance apply plan",
        "drivers_plan": "Drivers plan",
        "engine_missing": "Engine binary not found for this module.",
        "schema_refuse": "Report refused: {err}",
        "json_error": "Engine stdout is not parseable JSON: {err}",
        "timeout": "Engine timed out after {sec} seconds.",
        "scan_ok": "Scan finished. Gate {gate}. Rows {n}.",
        "scanning": "Scanning {module}...",
        "scanning_all": "Scanning the three engines...",
        "busy": "An engine command is already running.",
        "apply_need_scan": "Apply stays closed until a schema-valid scan exists.",
        "apply_blocked_helper": "Performance helper trust is FAIL. Repair helper ownership before apply.",
        "security_handoff": (
            "Full CVE apply stays in Security Center. This panel shows the plan and does not start a privileged helper."
        ),
        "security_center_missing": (
            "preceptor-security-center was not found. Run that window or the documented helper from the CVE product."
        ),
        "confirm_apply_title": "Confirm performance apply",
        "confirm_apply_body": (
            "Apply the allowlisted performance profile on this host?\n\n"
            "Helper trusted: {trusted}\n"
            "Reboot required: {reboot}\n\n"
            "Eligible steps:\n{steps}\n\n"
            "The panel will run:\n{argv}"
        ),
        "confirm_revert_title": "Confirm performance revert",
        "confirm_revert_body": "Restore the last performance apply?\n\nThe panel will run:\n{argv}",
        "confirm_drivers_title": "Confirm drivers apply",
        "confirm_drivers_body": (
            "Apply pending driver recipes on this host?\n\n"
            "Plan steps:\n{steps}\n\n"
            "The panel will run:\n{argv}"
        ),
        "apply_done": "Engine finished with exit {code}.",
        "nothing_to_install": "Drivers apply: nothing to install.",
        "pending_upgrades": "Drivers apply refused: pending upgrades. Scan again after the host is current.",
        "module_security": "Security",
        "module_performance": "Performance",
        "module_drivers": "Drivers",
        "host_line": "{host}  ·  gate {gate}",
        "log_ph": "Engine errors and apply stdout appear here.",
        "jump": "Open module",
        "offline_note": "Drivers scans stay offline in this wave.",
        "plan_empty": "No plan snapshot yet.",
        "yes": "yes",
        "no": "no",
    },
    "pt": {
        "window_title": "Preceptor OS — Painel",
        "eyebrow": "PRECEPTOR OS  ·  PAINEL DO HOST",
        "title": "Segurança, desempenho e drivers no mesmo host",
        "subtitle": "Varreduras só de leitura. O apply segue o contrato de confirmação de cada motor.",
        "nav_overview": "Visão geral",
        "nav_security": "Segurança",
        "nav_performance": "Desempenho",
        "nav_drivers": "Drivers",
        "locale_btn": "English",
        "scan_all": "Varrer tudo",
        "scan": "Varrer",
        "lookup": "Lookup",
        "plan": "Plano",
        "apply": "Aplicar",
        "revert": "Reverter",
        "open_security_center": "Abrir Security Center",
        "kpi_gate": "GATE",
        "kpi_fail": "FAIL",
        "kpi_warn": "WARN",
        "kpi_pass": "PASS",
        "kpi_critical": "CRÍTICAS",
        "kpi_kev": "KEV",
        "kpi_findings": "ACHADOS",
        "kpi_wait": "—",
        "col_module": "Módulo",
        "col_status": "Status",
        "col_severity": "Severidade",
        "col_id": "Id",
        "col_title": "Título",
        "col_detail": "Detalhe",
        "col_reco": "Recomendação",
        "filter_status": "Status",
        "filter_all": "Todos",
        "search_ph": "Filtrar por id, título, evidência, receita...",
        "detail_ph": "Selecione uma linha para inspecionar evidência e recomendação.",
        "no_match": "Nenhuma linha corresponde ao filtro atual.",
        "overview_table": "Achados normalizados do último scan válido de cada módulo",
        "security_table": "Achados CVE e checks de saúde",
        "perf_table": "Checks de desempenho",
        "drivers_table": "Achados do inventário de drivers",
        "update_plan": "Plano de update CVE",
        "perf_plan": "Plano de apply de desempenho",
        "drivers_plan": "Plano de drivers",
        "engine_missing": "Binário do motor não encontrado neste módulo.",
        "schema_refuse": "Relatório recusado: {err}",
        "json_error": "Stdout do motor não é JSON parseável: {err}",
        "timeout": "Motor excedeu o tempo limite de {sec} segundos.",
        "scan_ok": "Scan concluído. Gate {gate}. Linhas {n}.",
        "scanning": "A varrer {module}...",
        "scanning_all": "A varrer os três motores...",
        "busy": "Já existe um comando do motor em execução.",
        "apply_need_scan": "O apply permanece fechado até existir um scan com schema válido.",
        "apply_blocked_helper": "A confiança do helper de desempenho está FAIL. Corrija o ownership antes do apply.",
        "security_handoff": (
            "O apply completo de CVE fica no Security Center. Este painel mostra o plano e não inicia helper privilegiado."
        ),
        "security_center_missing": (
            "preceptor-security-center não foi encontrado. Abra essa janela ou o helper documentado do produto CVE."
        ),
        "confirm_apply_title": "Confirmar apply de desempenho",
        "confirm_apply_body": (
            "Aplicar o perfil de desempenho allowlisted neste host?\n\n"
            "Helper confiável: {trusted}\n"
            "Reboot necessário: {reboot}\n\n"
            "Passos elegíveis:\n{steps}\n\n"
            "O painel vai executar:\n{argv}"
        ),
        "confirm_revert_title": "Confirmar revert de desempenho",
        "confirm_revert_body": "Restaurar o último apply de desempenho?\n\nO painel vai executar:\n{argv}",
        "confirm_drivers_title": "Confirmar apply de drivers",
        "confirm_drivers_body": (
            "Aplicar receitas de drivers pendentes neste host?\n\n"
            "Passos do plano:\n{steps}\n\n"
            "O painel vai executar:\n{argv}"
        ),
        "apply_done": "Motor terminou com exit {code}.",
        "nothing_to_install": "Apply de drivers: nada para instalar.",
        "pending_upgrades": "Apply de drivers recusado: upgrades pendentes. Varra de novo com o host em dia.",
        "module_security": "Segurança",
        "module_performance": "Desempenho",
        "module_drivers": "Drivers",
        "host_line": "{host}  ·  gate {gate}",
        "log_ph": "Erros do motor e stdout de apply aparecem aqui.",
        "jump": "Abrir módulo",
        "offline_note": "Os scans de drivers permanecem offline nesta onda.",
        "plan_empty": "Ainda não há snapshot de plano.",
        "yes": "sim",
        "no": "não",
    },
}


def t(locale: str, key: str, **kwargs: object) -> str:
    table = STRINGS.get(locale) or STRINGS["en"]
    text = table.get(key) or STRINGS["en"][key]
    if kwargs:
        return text.format(**kwargs)
    return text
