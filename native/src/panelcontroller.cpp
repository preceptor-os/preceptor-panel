#include "panelcontroller.h"

#include <QClipboard>
#include <QCoreApplication>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QGuiApplication>
#include <QJsonDocument>
#include <QJsonObject>
#include <QStandardPaths>

namespace {

QString canonLocale(const QString &locale)
{
    return locale.trimmed().toLower().startsWith(QLatin1String("en"))
        ? QStringLiteral("en")
        : QStringLiteral("pt");
}

bool executableFile(const QString &path)
{
    const QFileInfo info(path);
    return info.isFile() && info.isExecutable();
}

} // namespace

PanelController::PanelController(QObject *parent)
    : QObject(parent)
{
    m_corePath = resolveCore();
    connect(&m_process, &QProcess::finished, this, &PanelController::handleFinished);
    connect(&m_process, &QProcess::errorOccurred, this, [this](QProcess::ProcessError error) {
        if (error == QProcess::FailedToStart) {
            setBusy(false);
            setErrorText(t(QStringLiteral("core_missing")));
            const Job job = m_job;
            m_job = Job::None;
            if (job == Job::Scan) {
                emit scanFinished(false);
            } else if (job == Job::Snapshot) {
                emit snapshotFinished(false);
            } else if (job == Job::Hide) {
                emit hideFinished(false);
            } else if (job == Job::Unhide) {
                emit unhideFinished(false);
            } else if (job == Job::Apply) {
                emit applyFinished(false);
            }
        }
    });
    if (!m_corePath.isEmpty()) {
        QProcess prefsProc;
        prefsProc.start(m_corePath, {QStringLiteral("prefs"), QStringLiteral("--json")});
        if (prefsProc.waitForFinished(2000) && prefsProc.exitCode() == 0) {
            const QJsonDocument doc = QJsonDocument::fromJson(prefsProc.readAllStandardOutput());
            if (doc.isObject()) {
                m_prefs = doc.object().toVariantMap();
                m_locale = canonLocale(m_prefs.value(QStringLiteral("locale")).toString());
            }
        }
    }
    refreshKnight();
    if (m_prefs.value(QStringLiteral("knight_autostart")).toBool()
        && m_knightStatus.value(QStringLiteral("available")).toBool()
        && m_knightStatus.value(QStringLiteral("instances")).toInt() == 0) {
        setKnightVisible(true);
    }
}

QString PanelController::resolveCore() const
{
    const QString exeDir = QCoreApplication::applicationDirPath();
    const QStringList candidates = {
        QDir(exeDir).filePath(QStringLiteral("preceptor-panel-core")),
        QDir(exeDir).filePath(QStringLiteral("../core/target/debug/preceptor-panel-core")),
        QDir(exeDir).filePath(QStringLiteral("../core/target/release/preceptor-panel-core")),
        QDir(exeDir).filePath(QStringLiteral("../../core/target/debug/preceptor-panel-core")),
        QDir(exeDir).filePath(QStringLiteral("../../core/target/release/preceptor-panel-core")),
    };
    for (const QString &candidate : candidates) {
        const QString cleaned = QDir::cleanPath(candidate);
        if (executableFile(cleaned)) {
            return QFileInfo(cleaned).absoluteFilePath();
        }
    }
    return QStandardPaths::findExecutable(QStringLiteral("preceptor-panel-core"));
}

QString PanelController::t(const QString &key) const
{
    static const QVariantMap pt = {
        {QStringLiteral("window_title"), QStringLiteral("Preceptor OS — Painel")},
        {QStringLiteral("eyebrow"), QStringLiteral("PRECEPTOR OS")},
        {QStringLiteral("search_ph"), QStringLiteral("Buscar categorias e achados")},
        {QStringLiteral("nav_overview"), QStringLiteral("Visão geral")},
        {QStringLiteral("nav_security"), QStringLiteral("Segurança")},
        {QStringLiteral("nav_updates"), QStringLiteral("Atualizações")},
        {QStringLiteral("nav_performance"), QStringLiteral("Desempenho")},
        {QStringLiteral("nav_drivers"), QStringLiteral("Drivers")},
        {QStringLiteral("nav_knight"), QStringLiteral("Preceptor Knight")},
        {QStringLiteral("nav_hidden"), QStringLiteral("Ocultos")},
        {QStringLiteral("nav_settings"), QStringLiteral("Configurações")},
        {QStringLiteral("locale_btn"), QStringLiteral("English")},
        {QStringLiteral("scan_all"), QStringLiteral("Varrer tudo")},
        {QStringLiteral("scan"), QStringLiteral("Varrer")},
        {QStringLiteral("scan_offline"), QStringLiteral("Varrer offline")},
        {QStringLiteral("export_json"), QStringLiteral("Exportar JSON")},
        {QStringLiteral("copy_plan"), QStringLiteral("Copiar plano")},
        {QStringLiteral("hide"), QStringLiteral("Ocultar")},
        {QStringLiteral("unhide"), QStringLiteral("Reexibir")},
        {QStringLiteral("close"), QStringLiteral("Fechar")},
        {QStringLiteral("cancel"), QStringLiteral("Cancelar")},
        {QStringLiteral("confirm_hide"), QStringLiteral("Ocultar achado")},
        {QStringLiteral("confirm_apply"), QStringLiteral("Aplicar atualização")},
        {QStringLiteral("apply_perf"), QStringLiteral("Aplicar configuração")},
        {QStringLiteral("perf_mode_heading"), QStringLiteral("Modo de uso")},
        {QStringLiteral("perf_mode_work"), QStringLiteral("Trabalho")},
        {QStringLiteral("perf_mode_game"), QStringLiteral("Jogo")},
        {QStringLiteral("perf_mode_battery"), QStringLiteral("Economia de bateria")},
        {QStringLiteral("perf_mode_work_body"), QStringLiteral("Trabalho contínuo: compilação, escritório e IDE. Define o perfil balanced.")},
        {QStringLiteral("perf_mode_game_body"), QStringLiteral("Jogo e carga pesada. Aplica memória, caches e o perfil performance.")},
        {QStringLiteral("perf_mode_battery_body"), QStringLiteral("Economia de bateria. Define o perfil power-saver.")},
        {QStringLiteral("perf_actions_heading"), QStringLiteral("O que esta configuração vai fazer")},
        {QStringLiteral("perf_current_profile"), QStringLiteral("Perfil atual:")},
        {QStringLiteral("perf_unknown"), QStringLiteral("desconhecido")},
        {QStringLiteral("revert_perf"), QStringLiteral("Reverter tuning")},
        {QStringLiteral("apply_drivers"), QStringLiteral("Atualizar drivers")},
        {QStringLiteral("applying"), QStringLiteral("Aplicando...")},
        {QStringLiteral("nothing_to_apply"), QStringLiteral("Nada pendente para aplicar neste host.")},
        {QStringLiteral("helper_missing"), QStringLiteral("Helper de apply não está instalado.")},
        {QStringLiteral("hide_title"), QStringLiteral("Ocultar este achado")},
        {QStringLiteral("hide_body"), QStringLiteral("O gate e os KPIs passam a ignorar o achado até você reexibi-lo.")},
        {QStringLiteral("hide_reason"), QStringLiteral("Motivo")},
        {QStringLiteral("apply_title"), QStringLiteral("Revisar atualização")},
        {QStringLiteral("detail_title"), QStringLiteral("Detalhe")},
        {QStringLiteral("detail_status"), QStringLiteral("Status")},
        {QStringLiteral("detail_severity"), QStringLiteral("Severidade")},
        {QStringLiteral("detail_module"), QStringLiteral("Módulo")},
        {QStringLiteral("detail_id"), QStringLiteral("Id")},
        {QStringLiteral("detail_evidence"), QStringLiteral("Evidência")},
        {QStringLiteral("detail_reco"), QStringLiteral("Recomendação")},
        {QStringLiteral("detail_reason"), QStringLiteral("Motivo")},
        {QStringLiteral("kpi_fail"), QStringLiteral("FAIL")},
        {QStringLiteral("kpi_warn"), QStringLiteral("WARN")},
        {QStringLiteral("kpi_pass"), QStringLiteral("PASS")},
        {QStringLiteral("kpi_hidden"), QStringLiteral("OCULTOS")},
        {QStringLiteral("kpi_critical"), QStringLiteral("CRÍTICAS")},
        {QStringLiteral("kpi_kev"), QStringLiteral("KEV")},
        {QStringLiteral("subtitle_wait"), QStringLiteral("Aguardando o primeiro snapshot deste host.")},
        {QStringLiteral("scanning"), QStringLiteral("Varrendo o host...")},
        {QStringLiteral("scan_ok"), QStringLiteral("Scan concluído.")},
        {QStringLiteral("snapshot_ok"), QStringLiteral("Snapshot atualizado.")},
        {QStringLiteral("hidden_ok"), QStringLiteral("Achado oculto.")},
        {QStringLiteral("unhidden_ok"), QStringLiteral("Achado reexibido.")},
        {QStringLiteral("export_ok"), QStringLiteral("JSON exportado.")},
        {QStringLiteral("apply_ok"), QStringLiteral("Atualização concluída.")},
        {QStringLiteral("core_missing"), QStringLiteral("Binário preceptor-panel-core não encontrado.")},
        {QStringLiteral("json_error"), QStringLiteral("O core devolveu JSON ilegível.")},
        {QStringLiteral("schema_refuse"), QStringLiteral("Snapshot recusado: schema_version inválido.")},
        {QStringLiteral("no_match"), QStringLiteral("Nenhum achado corresponde à busca.")},
        {QStringLiteral("no_hidden"), QStringLiteral("Nenhum achado oculto.")},
        {QStringLiteral("hidden_count"), QStringLiteral("%1 oculto(s)")},
        {QStringLiteral("no_findings"), QStringLiteral("Nenhum achado nesta seção.")},
        {QStringLiteral("busy"), QStringLiteral("O core já está em execução.")},
        {QStringLiteral("select_hint"), QStringLiteral("Selecione um achado para ver evidência e recomendação.")},
        {QStringLiteral("reason_vendor_wait"), QStringLiteral("Aguardando atualização do fabricante")},
        {QStringLiteral("reason_accepted"), QStringLiteral("Risco aceito")},
        {QStringLiteral("reason_deferred"), QStringLiteral("Adiado")},
        {QStringLiteral("reason_false_positive"), QStringLiteral("Falso positivo")},
        {QStringLiteral("gate_BLOQUEADO"), QStringLiteral("BLOQUEADO")},
        {QStringLiteral("gate_ATENCAO"), QStringLiteral("ATENÇÃO")},
        {QStringLiteral("gate_PARCIAL"), QStringLiteral("PARCIAL")},
        {QStringLiteral("gate_LIMPO"), QStringLiteral("LIMPO")},
        {QStringLiteral("modules_heading"), QStringLiteral("Módulos")},
        {QStringLiteral("findings_heading"), QStringLiteral("Achados")},
        {QStringLiteral("updates_heading"), QStringLiteral("Atualizações pendentes")},
        {QStringLiteral("provider_pacman"), QStringLiteral("Sistema, kernel e aplicativos")},
        {QStringLiteral("provider_flatpak"), QStringLiteral("Flatpak do usuário")},
        {QStringLiteral("provider_antigravity"), QStringLiteral("Antigravity")},
        {QStringLiteral("state_current"), QStringLiteral("Em dia")},
        {QStringLiteral("state_missing"), QStringLiteral("Sem dados")},
        {QStringLiteral("state_offline"), QStringLiteral("Offline")},
        {QStringLiteral("state_available"), QStringLiteral("Desatualizado")},
        {QStringLiteral("state_partial"), QStringLiteral("Falha parcial")},
        {QStringLiteral("state_stale"), QStringLiteral("Consulta vencida")},
        {QStringLiteral("reboot_yes"), QStringLiteral("Reinício recomendado após a atualização.")},
        {QStringLiteral("boot_impact"), QStringLiteral("Há pacotes com impacto no boot.")},
        {QStringLiteral("full_upgrade"), QStringLiteral("A atualização do sistema é integral. Pacotes isolados não são aplicados.")},
        {QStringLiteral("health_heading"), QStringLiteral("Saúde de boot e hardening")},
        {QStringLiteral("plan_heading"), QStringLiteral("Plano seguro")},
        {QStringLiteral("log_heading"), QStringLiteral("Registro da operação")},
        {QStringLiteral("knight_missing"), QStringLiteral("Plasma 6 ou o widget não estão disponíveis. O painel continua funcionando.")},
        {QStringLiteral("knight_plasma_missing"), QStringLiteral("Plasma 6 não está disponível nesta sessão. O painel continua funcionando.")},
        {QStringLiteral("knight_widget_missing"), QStringLiteral("O widget Preceptor Knight não está instalado. Instale o pacote para ativar o mascote.")},
        {QStringLiteral("knight_install"), QStringLiteral("Instalar widget")},
        {QStringLiteral("knight_install_ok"), QStringLiteral("Widget Preceptor Knight instalado.")},
        {QStringLiteral("knight_install_fail"), QStringLiteral("Não foi possível instalar o widget Preceptor Knight.")},
        {QStringLiteral("knight_show"), QStringLiteral("Mostrar no desktop")},
        {QStringLiteral("knight_autostart"), QStringLiteral("Iniciar com a sessão")},
        {QStringLiteral("knight_animations"), QStringLiteral("Animações")},
        {QStringLiteral("knight_notifications"), QStringLiteral("Avisos do cavaleiro")},
        {QStringLiteral("settings_locale"), QStringLiteral("Idioma")},
        {QStringLiteral("settings_notifications"), QStringLiteral("Notificações do painel")},
        {QStringLiteral("updates_summary"), QStringLiteral("Pacman %1 · Flatpak %2 · Antigravity %3")},
    };
    static const QVariantMap en = {
        {QStringLiteral("window_title"), QStringLiteral("Preceptor OS — Panel")},
        {QStringLiteral("eyebrow"), QStringLiteral("PRECEPTOR OS")},
        {QStringLiteral("search_ph"), QStringLiteral("Search categories and findings")},
        {QStringLiteral("nav_overview"), QStringLiteral("Overview")},
        {QStringLiteral("nav_security"), QStringLiteral("Security")},
        {QStringLiteral("nav_updates"), QStringLiteral("Updates")},
        {QStringLiteral("nav_performance"), QStringLiteral("Performance")},
        {QStringLiteral("nav_drivers"), QStringLiteral("Drivers")},
        {QStringLiteral("nav_knight"), QStringLiteral("Preceptor Knight")},
        {QStringLiteral("nav_hidden"), QStringLiteral("Hidden")},
        {QStringLiteral("nav_settings"), QStringLiteral("Settings")},
        {QStringLiteral("locale_btn"), QStringLiteral("Português")},
        {QStringLiteral("scan_all"), QStringLiteral("Scan all")},
        {QStringLiteral("scan"), QStringLiteral("Scan")},
        {QStringLiteral("scan_offline"), QStringLiteral("Offline scan")},
        {QStringLiteral("export_json"), QStringLiteral("Export JSON")},
        {QStringLiteral("copy_plan"), QStringLiteral("Copy plan")},
        {QStringLiteral("hide"), QStringLiteral("Hide")},
        {QStringLiteral("unhide"), QStringLiteral("Unhide")},
        {QStringLiteral("close"), QStringLiteral("Close")},
        {QStringLiteral("cancel"), QStringLiteral("Cancel")},
        {QStringLiteral("confirm_hide"), QStringLiteral("Hide finding")},
        {QStringLiteral("confirm_apply"), QStringLiteral("Apply update")},
        {QStringLiteral("apply_perf"), QStringLiteral("Apply configuration")},
        {QStringLiteral("perf_mode_heading"), QStringLiteral("Usage mode")},
        {QStringLiteral("perf_mode_work"), QStringLiteral("Work")},
        {QStringLiteral("perf_mode_game"), QStringLiteral("Gaming")},
        {QStringLiteral("perf_mode_battery"), QStringLiteral("Battery saver")},
        {QStringLiteral("perf_mode_work_body"), QStringLiteral("Sustained work: builds, office and IDE. Sets the balanced profile.")},
        {QStringLiteral("perf_mode_game_body"), QStringLiteral("Gaming and heavy load. Applies memory, caches and the performance profile.")},
        {QStringLiteral("perf_mode_battery_body"), QStringLiteral("Battery saver. Sets the power-saver profile.")},
        {QStringLiteral("perf_actions_heading"), QStringLiteral("What this configuration will do")},
        {QStringLiteral("perf_current_profile"), QStringLiteral("Current profile:")},
        {QStringLiteral("perf_unknown"), QStringLiteral("unknown")},
        {QStringLiteral("revert_perf"), QStringLiteral("Revert tuning")},
        {QStringLiteral("apply_drivers"), QStringLiteral("Update drivers")},
        {QStringLiteral("applying"), QStringLiteral("Applying...")},
        {QStringLiteral("nothing_to_apply"), QStringLiteral("Nothing pending to apply on this host.")},
        {QStringLiteral("helper_missing"), QStringLiteral("The apply helper is not installed.")},
        {QStringLiteral("hide_title"), QStringLiteral("Hide this finding")},
        {QStringLiteral("hide_body"), QStringLiteral("The gate and KPIs ignore this finding until you unhide it.")},
        {QStringLiteral("hide_reason"), QStringLiteral("Reason")},
        {QStringLiteral("apply_title"), QStringLiteral("Review update")},
        {QStringLiteral("detail_title"), QStringLiteral("Detail")},
        {QStringLiteral("detail_status"), QStringLiteral("Status")},
        {QStringLiteral("detail_severity"), QStringLiteral("Severity")},
        {QStringLiteral("detail_module"), QStringLiteral("Module")},
        {QStringLiteral("detail_id"), QStringLiteral("Id")},
        {QStringLiteral("detail_evidence"), QStringLiteral("Evidence")},
        {QStringLiteral("detail_reco"), QStringLiteral("Recommendation")},
        {QStringLiteral("detail_reason"), QStringLiteral("Reason")},
        {QStringLiteral("kpi_fail"), QStringLiteral("FAIL")},
        {QStringLiteral("kpi_warn"), QStringLiteral("WARN")},
        {QStringLiteral("kpi_pass"), QStringLiteral("PASS")},
        {QStringLiteral("kpi_hidden"), QStringLiteral("HIDDEN")},
        {QStringLiteral("kpi_critical"), QStringLiteral("CRITICAL")},
        {QStringLiteral("kpi_kev"), QStringLiteral("KEV")},
        {QStringLiteral("subtitle_wait"), QStringLiteral("Waiting for the first snapshot of this host.")},
        {QStringLiteral("scanning"), QStringLiteral("Scanning the host...")},
        {QStringLiteral("scan_ok"), QStringLiteral("Scan finished.")},
        {QStringLiteral("snapshot_ok"), QStringLiteral("Snapshot updated.")},
        {QStringLiteral("hidden_ok"), QStringLiteral("Finding hidden.")},
        {QStringLiteral("unhidden_ok"), QStringLiteral("Finding restored.")},
        {QStringLiteral("export_ok"), QStringLiteral("JSON exported.")},
        {QStringLiteral("apply_ok"), QStringLiteral("Update finished.")},
        {QStringLiteral("core_missing"), QStringLiteral("preceptor-panel-core binary was not found.")},
        {QStringLiteral("json_error"), QStringLiteral("The core returned unreadable JSON.")},
        {QStringLiteral("schema_refuse"), QStringLiteral("Snapshot refused: invalid schema_version.")},
        {QStringLiteral("no_match"), QStringLiteral("No finding matches the current search.")},
        {QStringLiteral("no_hidden"), QStringLiteral("No hidden findings.")},
        {QStringLiteral("hidden_count"), QStringLiteral("%1 hidden")},
        {QStringLiteral("no_findings"), QStringLiteral("No findings in this section.")},
        {QStringLiteral("busy"), QStringLiteral("The core is already running.")},
        {QStringLiteral("select_hint"), QStringLiteral("Select a finding to inspect evidence and recommendation.")},
        {QStringLiteral("reason_vendor_wait"), QStringLiteral("Waiting for vendor update")},
        {QStringLiteral("reason_accepted"), QStringLiteral("Accepted risk")},
        {QStringLiteral("reason_deferred"), QStringLiteral("Deferred")},
        {QStringLiteral("reason_false_positive"), QStringLiteral("False positive")},
        {QStringLiteral("gate_BLOQUEADO"), QStringLiteral("BLOCKED")},
        {QStringLiteral("gate_ATENCAO"), QStringLiteral("ATTENTION")},
        {QStringLiteral("gate_PARCIAL"), QStringLiteral("PARTIAL")},
        {QStringLiteral("gate_LIMPO"), QStringLiteral("CLEAN")},
        {QStringLiteral("modules_heading"), QStringLiteral("Modules")},
        {QStringLiteral("findings_heading"), QStringLiteral("Findings")},
        {QStringLiteral("updates_heading"), QStringLiteral("Pending updates")},
        {QStringLiteral("provider_pacman"), QStringLiteral("System, kernel and applications")},
        {QStringLiteral("provider_flatpak"), QStringLiteral("User Flatpak")},
        {QStringLiteral("provider_antigravity"), QStringLiteral("Antigravity")},
        {QStringLiteral("state_current"), QStringLiteral("Up to date")},
        {QStringLiteral("state_missing"), QStringLiteral("No data")},
        {QStringLiteral("state_offline"), QStringLiteral("Offline")},
        {QStringLiteral("state_available"), QStringLiteral("Updates available")},
        {QStringLiteral("state_partial"), QStringLiteral("Partial failure")},
        {QStringLiteral("state_stale"), QStringLiteral("Stale scan")},
        {QStringLiteral("reboot_yes"), QStringLiteral("A reboot is recommended after the update.")},
        {QStringLiteral("boot_impact"), QStringLiteral("Some packages affect boot.")},
        {QStringLiteral("full_upgrade"), QStringLiteral("The system update is a full upgrade. Isolated packages are not applied.")},
        {QStringLiteral("health_heading"), QStringLiteral("Boot health and hardening")},
        {QStringLiteral("plan_heading"), QStringLiteral("Safe plan")},
        {QStringLiteral("log_heading"), QStringLiteral("Operation log")},
        {QStringLiteral("knight_missing"), QStringLiteral("Plasma 6 or the widget is unavailable. The panel still works.")},
        {QStringLiteral("knight_plasma_missing"), QStringLiteral("Plasma 6 is not available in this session. The panel still works.")},
        {QStringLiteral("knight_widget_missing"), QStringLiteral("The Preceptor Knight widget is not installed. Install the package to enable the mascot.")},
        {QStringLiteral("knight_install"), QStringLiteral("Install widget")},
        {QStringLiteral("knight_install_ok"), QStringLiteral("Preceptor Knight widget installed.")},
        {QStringLiteral("knight_install_fail"), QStringLiteral("Could not install the Preceptor Knight widget.")},
        {QStringLiteral("knight_show"), QStringLiteral("Show on desktop")},
        {QStringLiteral("knight_autostart"), QStringLiteral("Start with the session")},
        {QStringLiteral("knight_animations"), QStringLiteral("Animations")},
        {QStringLiteral("knight_notifications"), QStringLiteral("Knight alerts")},
        {QStringLiteral("settings_locale"), QStringLiteral("Language")},
        {QStringLiteral("settings_notifications"), QStringLiteral("Panel notifications")},
        {QStringLiteral("updates_summary"), QStringLiteral("Pacman %1 · Flatpak %2 · Antigravity %3")},
    };
    const QVariantMap &table = m_locale == QLatin1String("en") ? en : pt;
    const QString value = table.value(key).toString();
    if (!value.isEmpty()) {
        return value;
    }
    return pt.value(key).toString();
}

QString PanelController::reasonLabel(const QString &reason) const
{
    return t(QStringLiteral("reason_") + reason);
}

QString PanelController::gateLabel(const QString &gate) const
{
    const QString key = QStringLiteral("gate_") + gate;
    const QString labeled = t(key);
    return labeled.isEmpty() ? gate : labeled;
}

QString PanelController::updateStateLabel(const QString &state) const
{
    const QString labeled = t(QStringLiteral("state_") + state);
    return labeled.isEmpty() ? state : labeled;
}

void PanelController::setBusy(bool busy)
{
    if (m_busy == busy) {
        return;
    }
    m_busy = busy;
    emit busyChanged();
}

void PanelController::setErrorText(const QString &text)
{
    if (m_errorText == text) {
        return;
    }
    m_errorText = text;
    emit errorTextChanged();
}

void PanelController::setStatusText(const QString &text)
{
    if (m_statusText == text) {
        return;
    }
    m_statusText = text;
    emit statusTextChanged();
}

void PanelController::setCurrentPage(const QString &page)
{
    if (m_currentPage == page) {
        return;
    }
    m_currentPage = page;
    clearSelection();
    emit currentPageChanged();
    emit viewChanged();
    if (m_currentPage == QLatin1String("knight")) {
        refreshKnight();
    }
    if (m_currentPage == QLatin1String("performance")) {
        previewModule(QStringLiteral("performance"));
    }
}

void PanelController::setSearchQuery(const QString &query)
{
    if (m_searchQuery == query) {
        return;
    }
    m_searchQuery = query;
    emit searchQueryChanged();
    emit viewChanged();
}

void PanelController::toggleLocale()
{
    setLocale(m_locale == QLatin1String("en") ? QStringLiteral("pt") : QStringLiteral("en"));
}

void PanelController::setLocale(const QString &locale)
{
    const QString next = canonLocale(locale);
    if (m_locale == next) {
        return;
    }
    m_locale = next;
    emit localeChanged();
    emit viewChanged();
    m_reloadSnapshot = true;
    setPref(QStringLiteral("locale"), next);
}

void PanelController::scanAll()
{
    if (m_busy) {
        setStatusText(t(QStringLiteral("busy")));
        return;
    }
    setStatusText(t(QStringLiteral("scanning")));
    runCore(Job::Scan, {QStringLiteral("scan"), QStringLiteral("--json"), QStringLiteral("--lang"), m_locale});
}

void PanelController::scanOffline()
{
    if (m_busy) {
        setStatusText(t(QStringLiteral("busy")));
        return;
    }
    setStatusText(t(QStringLiteral("scanning")));
    runCore(Job::Scan,
            {QStringLiteral("scan"),
             QStringLiteral("--json"),
             QStringLiteral("--lang"),
             m_locale,
             QStringLiteral("--offline")});
}

void PanelController::scanSection()
{
    scanAll();
}

void PanelController::loadSnapshot()
{
    if (m_busy) {
        return;
    }
    runCore(Job::Snapshot,
            {QStringLiteral("snapshot"), QStringLiteral("--json"), QStringLiteral("--lang"), m_locale});
}

void PanelController::loadPrefs()
{
    if (m_busy || m_corePath.isEmpty()) {
        return;
    }
    runCore(Job::Prefs, {QStringLiteral("prefs"), QStringLiteral("--json")});
}

void PanelController::setPref(const QString &key, const QString &value)
{
    if (m_busy) {
        setStatusText(t(QStringLiteral("busy")));
        return;
    }
    runCore(Job::PrefsSet,
            {QStringLiteral("prefs-set"),
             QStringLiteral("--json"),
             QStringLiteral("--key"),
             key,
             QStringLiteral("--value"),
             value});
}

void PanelController::hideFinding(const QString &module, const QString &id, const QString &reason)
{
    if (m_busy) {
        setStatusText(t(QStringLiteral("busy")));
        return;
    }
    const QString useReason = reason.trimmed().isEmpty() ? QStringLiteral("vendor_wait") : reason.trimmed();
    runCore(Job::Hide,
            {QStringLiteral("hide"),
             QStringLiteral("--module"),
             module,
             QStringLiteral("--id"),
             id,
             QStringLiteral("--reason"),
             useReason});
}

void PanelController::unhideFinding(const QString &module, const QString &id)
{
    if (m_busy) {
        setStatusText(t(QStringLiteral("busy")));
        return;
    }
    runCore(Job::Unhide,
            {QStringLiteral("unhide"), QStringLiteral("--module"), module, QStringLiteral("--id"), id});
}

void PanelController::previewApply(const QString &provider)
{
    if (m_busy) {
        setStatusText(t(QStringLiteral("busy")));
        return;
    }
    m_pendingProvider = provider;
    runCore(Job::Preview,
            {QStringLiteral("preview"), QStringLiteral("--json"), QStringLiteral("--provider"), provider});
}

void PanelController::applyProvider(const QString &provider, const QString &planId)
{
    if (m_busy) {
        setStatusText(t(QStringLiteral("busy")));
        return;
    }
    if (planId.trimmed().isEmpty()) {
        setErrorText(t(QStringLiteral("busy")));
        return;
    }
    setStatusText(t(QStringLiteral("applying")));
    runCore(Job::Apply,
            {QStringLiteral("apply"),
             QStringLiteral("--json"),
             QStringLiteral("--provider"),
             provider,
             QStringLiteral("--confirm"),
             QStringLiteral("--plan-id"),
             planId});
}

void PanelController::previewModule(const QString &module)
{
    if (m_busy) {
        setStatusText(t(QStringLiteral("busy")));
        return;
    }
    runCore(Job::PreviewModule,
            {QStringLiteral("preview-module"),
             QStringLiteral("--json"),
             QStringLiteral("--module"),
             module,
             QStringLiteral("--lang"),
             m_locale});
}

void PanelController::applyModule(const QString &module)
{
    if (m_busy) {
        setStatusText(t(QStringLiteral("busy")));
        return;
    }
    setStatusText(t(QStringLiteral("applying")));
    runCore(Job::ApplyModule,
            {QStringLiteral("apply-module"),
             QStringLiteral("--json"),
             QStringLiteral("--module"),
             module,
             QStringLiteral("--confirm"),
             QStringLiteral("--lang"),
             m_locale});
}

void PanelController::revertPerformance()
{
    if (m_busy) {
        setStatusText(t(QStringLiteral("busy")));
        return;
    }
    setStatusText(t(QStringLiteral("applying")));
    runCore(Job::RevertModule,
            {QStringLiteral("revert-module"),
             QStringLiteral("--json"),
             QStringLiteral("--module"),
             QStringLiteral("performance"),
             QStringLiteral("--confirm")});
}

void PanelController::exportSnapshot()
{
    if (m_busy) {
        setStatusText(t(QStringLiteral("busy")));
        return;
    }
    runCore(Job::Export,
            {QStringLiteral("export"), QStringLiteral("--json"), QStringLiteral("--lang"), m_locale});
}

void PanelController::copyText(const QString &text)
{
    if (QClipboard *clipboard = QGuiApplication::clipboard()) {
        clipboard->setText(text);
    }
}

QString PanelController::planPreview() const
{
    const QVariantMap updates = m_snapshot.value(QStringLiteral("updates")).toMap();
    const QVariantList steps = updates.value(QStringLiteral("steps")).toList();
    QStringList lines;
    for (const QVariant &step : steps) {
        lines.append(step.toString());
    }
    const QString warning = updates.value(QStringLiteral("warning_note")).toString();
    if (!warning.isEmpty()) {
        lines.append(warning);
    }
    return lines.join(QLatin1Char('\n'));
}

void PanelController::selectFinding(const QString &module, const QString &id)
{
    const QVariantList rows = sourceFindings() + hiddenFindings();
    for (const QVariant &item : rows) {
        const QVariantMap row = item.toMap();
        if (row.value(QStringLiteral("module")).toString() == module
            && row.value(QStringLiteral("id")).toString() == id) {
            m_selectedFinding = row;
            emit selectedFindingChanged();
            return;
        }
    }
}

void PanelController::clearSelection()
{
    if (m_selectedFinding.isEmpty()) {
        return;
    }
    m_selectedFinding.clear();
    emit selectedFindingChanged();
}

void PanelController::runCore(Job job, const QStringList &args)
{
    if (m_corePath.isEmpty()) {
        m_corePath = resolveCore();
        emit corePathChanged();
    }
    if (m_corePath.isEmpty()) {
        setErrorText(t(QStringLiteral("core_missing")));
        if (job == Job::Scan) {
            emit scanFinished(false);
        } else if (job == Job::Snapshot) {
            emit snapshotFinished(false);
        } else if (job == Job::Hide) {
            emit hideFinished(false);
        } else if (job == Job::Unhide) {
            emit unhideFinished(false);
        } else if (job == Job::Apply) {
            emit applyFinished(false);
        }
        return;
    }
    m_job = job;
    setBusy(true);
    setErrorText(QString());
    m_process.start(m_corePath, args);
}

bool PanelController::applySnapshotJson(const QByteArray &bytes, QString *error)
{
    QJsonParseError parseError;
    const QJsonDocument doc = QJsonDocument::fromJson(bytes, &parseError);
    if (parseError.error != QJsonParseError::NoError || !doc.isObject()) {
        if (error) {
            *error = t(QStringLiteral("json_error"));
        }
        return false;
    }
    const QJsonObject obj = doc.object();
    if (obj.value(QStringLiteral("schema_version")).toInt() != 1) {
        if (error) {
            *error = t(QStringLiteral("schema_refuse"));
        }
        return false;
    }
    m_snapshot = obj.toVariantMap();
    emit snapshotChanged();
    emit viewChanged();
    refreshSelection();
    return true;
}

void PanelController::handleFinished(int exitCode, QProcess::ExitStatus status)
{
    const Job job = m_job;
    m_job = Job::None;
    setBusy(false);

    const QByteArray out = m_process.readAllStandardOutput();
    const QByteArray err = m_process.readAllStandardError();
    const bool processOk = status == QProcess::NormalExit && exitCode == 0;

    auto fail = [&](const QString &message) {
        setErrorText(message);
        if (job == Job::Scan) {
            emit scanFinished(false);
        } else if (job == Job::Snapshot) {
            emit snapshotFinished(false);
        } else if (job == Job::Hide) {
            emit hideFinished(false);
        } else if (job == Job::Unhide) {
            emit unhideFinished(false);
        } else if (job == Job::Apply) {
            emit applyFinished(false);
        }
    };

    if (job == Job::Apply) {
        QJsonParseError parseError;
        const QJsonDocument doc = QJsonDocument::fromJson(out, &parseError);
        if (parseError.error == QJsonParseError::NoError && doc.isObject()) {
            const QJsonObject obj = doc.object();
            m_applyLog = obj.value(QStringLiteral("log")).toString();
            emit applyChanged();
            const bool ok = obj.value(QStringLiteral("ok")).toBool();
            if (ok) {
                setStatusText(t(QStringLiteral("apply_ok")));
                emit applyFinished(true);
                scanAll();
            } else {
                fail(obj.value(QStringLiteral("log")).toString().isEmpty()
                         ? obj.value(QStringLiteral("status")).toString()
                         : obj.value(QStringLiteral("log")).toString());
            }
            return;
        }
    }

    if (job == Job::ApplyModule || job == Job::RevertModule) {
        QJsonParseError parseError;
        const QJsonDocument doc = QJsonDocument::fromJson(out, &parseError);
        if (parseError.error == QJsonParseError::NoError && doc.isObject()) {
            const QJsonObject obj = doc.object();
            m_applyLog = obj.value(QStringLiteral("log")).toString();
            emit applyChanged();
            if (obj.value(QStringLiteral("ok")).toBool()) {
                setStatusText(t(QStringLiteral("apply_ok")));
                emit applyFinished(true);
                scanAll();
            } else {
                fail(m_applyLog.isEmpty() ? obj.value(QStringLiteral("status")).toString() : m_applyLog);
            }
            return;
        }
    }

    if (!processOk) {
        const QString detail = QString::fromUtf8(err).trimmed();
        fail(detail.isEmpty() ? t(QStringLiteral("json_error")) : detail);
        return;
    }

    if (job == Job::Hide || job == Job::Unhide) {
        setStatusText(job == Job::Hide ? t(QStringLiteral("hidden_ok")) : t(QStringLiteral("unhidden_ok")));
        if (job == Job::Hide) {
            emit hideFinished(true);
        } else {
            emit unhideFinished(true);
        }
        loadSnapshot();
        return;
    }

    if (job == Job::Prefs || job == Job::PrefsSet) {
        QJsonParseError parseError;
        const QJsonDocument doc = QJsonDocument::fromJson(out, &parseError);
        if (parseError.error != QJsonParseError::NoError || !doc.isObject()) {
            fail(t(QStringLiteral("json_error")));
            return;
        }
        m_prefs = doc.object().toVariantMap();
        const QString stored = canonLocale(m_prefs.value(QStringLiteral("locale")).toString());
        if (stored != m_locale && job == Job::Prefs) {
            m_locale = stored;
            emit localeChanged();
        }
        emit prefsChanged();
        emit viewChanged();
        if (m_reloadSnapshot) {
            m_reloadSnapshot = false;
            loadSnapshot();
            return;
        }
        if (m_currentPage == QLatin1String("performance")) {
            previewModule(QStringLiteral("performance"));
        }
        return;
    }

    if (job == Job::Preview || job == Job::PreviewModule) {
        QJsonParseError parseError;
        const QJsonDocument doc = QJsonDocument::fromJson(out, &parseError);
        if (parseError.error != QJsonParseError::NoError || !doc.isObject()) {
            fail(t(QStringLiteral("json_error")));
            return;
        }
        m_applyPreview = doc.object().toVariantMap();
        emit applyChanged();
        return;
    }

    if (job == Job::Export) {
        const QString config = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation);
        const QString dir = QDir(config).filePath(QStringLiteral("preceptor-panel"));
        QDir().mkpath(dir);
        const QString path = QDir(dir).filePath(QStringLiteral("export-snapshot.json"));
        QFile file(path);
        if (!file.open(QIODevice::WriteOnly | QIODevice::Truncate)) {
            fail(t(QStringLiteral("json_error")));
            return;
        }
        file.write(out);
        file.close();
        m_exportPath = path;
        emit applyChanged();
        setStatusText(t(QStringLiteral("export_ok")));
        return;
    }

    QString parseError;
    if (!applySnapshotJson(out, &parseError)) {
        fail(parseError);
        return;
    }

    if (job == Job::Scan) {
        setStatusText(t(QStringLiteral("scan_ok")));
        emit scanFinished(true);
    } else {
        setStatusText(t(QStringLiteral("snapshot_ok")));
        emit snapshotFinished(true);
    }
    if (m_currentPage == QLatin1String("performance")) {
        previewModule(QStringLiteral("performance"));
    }
}

QVariantList PanelController::sourceFindings() const
{
    return m_snapshot.value(QStringLiteral("findings")).toList();
}

QVariantMap PanelController::moduleMap(const QString &module) const
{
    return m_snapshot.value(QStringLiteral("modules")).toMap().value(module).toMap();
}

QString PanelController::moduleGate(const QString &module) const
{
    return moduleMap(module).value(QStringLiteral("gate")).toString();
}

bool PanelController::matchesQuery(const QVariantMap &row) const
{
    const QString q = m_searchQuery.trimmed();
    if (q.isEmpty()) {
        return true;
    }
    const QString blob = QStringList{
        row.value(QStringLiteral("id")).toString(),
        row.value(QStringLiteral("title")).toString(),
        row.value(QStringLiteral("detail")).toString(),
        row.value(QStringLiteral("recommendation")).toString(),
        row.value(QStringLiteral("status")).toString(),
        row.value(QStringLiteral("severity")).toString(),
        row.value(QStringLiteral("module")).toString(),
        row.value(QStringLiteral("reason_label")).toString(),
    }.join(QLatin1Char(' '));
    return blob.contains(q, Qt::CaseInsensitive);
}

bool PanelController::categoryMatches(const QString &pageId, const QString &label) const
{
    const QString q = m_searchQuery.trimmed();
    if (q.isEmpty()) {
        return true;
    }
    if (label.contains(q, Qt::CaseInsensitive) || pageId.contains(q, Qt::CaseInsensitive)) {
        return true;
    }
    if (pageId == QLatin1String("updates") || pageId == QLatin1String("knight")
        || pageId == QLatin1String("settings")) {
        return label.contains(q, Qt::CaseInsensitive);
    }
    const QVariantList rows = pageId == QLatin1String("hidden")
        ? m_snapshot.value(QStringLiteral("hidden")).toList()
        : sourceFindings();
    for (const QVariant &item : rows) {
        const QVariantMap row = item.toMap();
        if (pageId != QLatin1String("overview") && pageId != QLatin1String("hidden")
            && row.value(QStringLiteral("module")).toString() != pageId) {
            continue;
        }
        if (matchesQuery(row)) {
            return true;
        }
    }
    return false;
}

QVariantList PanelController::categories() const
{
    const QList<QPair<QString, QString>> defs = {
        {QStringLiteral("overview"), t(QStringLiteral("nav_overview"))},
        {QStringLiteral("security"), t(QStringLiteral("nav_security"))},
        {QStringLiteral("updates"), t(QStringLiteral("nav_updates"))},
        {QStringLiteral("performance"), t(QStringLiteral("nav_performance"))},
        {QStringLiteral("drivers"), t(QStringLiteral("nav_drivers"))},
        {QStringLiteral("knight"), t(QStringLiteral("nav_knight"))},
        {QStringLiteral("hidden"), t(QStringLiteral("nav_hidden"))},
        {QStringLiteral("settings"), t(QStringLiteral("nav_settings"))},
    };
    QVariantList out;
    for (const auto &def : defs) {
        if (!categoryMatches(def.first, def.second)) {
            continue;
        }
        QVariantMap row;
        row.insert(QStringLiteral("id"), def.first);
        row.insert(QStringLiteral("label"), def.second);
        QString icon = QStringLiteral("go-home");
        if (def.first == QLatin1String("security")) {
            icon = QStringLiteral("security-high");
        } else if (def.first == QLatin1String("updates")) {
            icon = QStringLiteral("system-software-update");
        } else if (def.first == QLatin1String("performance")) {
            icon = QStringLiteral("speedometer");
        } else if (def.first == QLatin1String("drivers")) {
            icon = QStringLiteral("drive-harddisk");
        } else if (def.first == QLatin1String("knight")) {
            icon = QStringLiteral("games-config-board");
        } else if (def.first == QLatin1String("hidden")) {
            icon = QStringLiteral("view-hidden");
        } else if (def.first == QLatin1String("settings")) {
            icon = QStringLiteral("configure");
        }
        row.insert(QStringLiteral("icon"), icon);
        QString gate;
        if (def.first == QLatin1String("overview")) {
            gate = m_snapshot.value(QStringLiteral("gate")).toString();
        } else if (def.first == QLatin1String("security") || def.first == QLatin1String("performance")
                   || def.first == QLatin1String("drivers")) {
            gate = moduleGate(def.first);
        }
        row.insert(QStringLiteral("gate"), gate);
        out.append(row);
    }
    return out;
}

QVariantList PanelController::findings() const
{
    QVariantList out;
    const bool hiddenPage = m_currentPage == QLatin1String("hidden");
    const QVariantList rows = hiddenPage ? m_snapshot.value(QStringLiteral("hidden")).toList()
                                         : sourceFindings();
    for (const QVariant &item : rows) {
        const QVariantMap row = item.toMap();
        if (!hiddenPage && m_currentPage != QLatin1String("overview")
            && row.value(QStringLiteral("module")).toString() != m_currentPage) {
            continue;
        }
        if (!matchesQuery(row)) {
            continue;
        }
        out.append(row);
    }
    return out;
}

QVariantList PanelController::hiddenFindings() const
{
    return m_snapshot.value(QStringLiteral("hidden")).toList();
}

QString PanelController::pageTitle() const
{
    if (m_currentPage == QLatin1String("security")) {
        return t(QStringLiteral("nav_security"));
    }
    if (m_currentPage == QLatin1String("updates")) {
        return t(QStringLiteral("nav_updates"));
    }
    if (m_currentPage == QLatin1String("performance")) {
        return t(QStringLiteral("nav_performance"));
    }
    if (m_currentPage == QLatin1String("drivers")) {
        return t(QStringLiteral("nav_drivers"));
    }
    if (m_currentPage == QLatin1String("knight")) {
        return t(QStringLiteral("nav_knight"));
    }
    if (m_currentPage == QLatin1String("hidden")) {
        return t(QStringLiteral("nav_hidden"));
    }
    if (m_currentPage == QLatin1String("settings")) {
        return t(QStringLiteral("nav_settings"));
    }
    return t(QStringLiteral("nav_overview"));
}

QString PanelController::pageSubtitle() const
{
    if (!hasSnapshot()) {
        return t(QStringLiteral("subtitle_wait"));
    }
    if (m_currentPage == QLatin1String("updates")) {
        const QVariantMap updates = m_snapshot.value(QStringLiteral("updates")).toMap();
        return t(QStringLiteral("updates_summary"))
            .arg(updates.value(QStringLiteral("pacman")).toMap().value(QStringLiteral("count")).toInt())
            .arg(updates.value(QStringLiteral("flatpak")).toMap().value(QStringLiteral("count")).toInt())
            .arg(updates.value(QStringLiteral("antigravity")).toMap().value(QStringLiteral("count")).toInt());
    }
    if (m_currentPage == QLatin1String("knight")) {
        return t(QStringLiteral("nav_knight"));
    }
    if (m_currentPage == QLatin1String("settings")) {
        return t(QStringLiteral("nav_settings"));
    }
    const QVariantMap kpis = m_snapshot.value(QStringLiteral("kpis")).toMap();
    if (m_currentPage == QLatin1String("hidden")) {
        return t(QStringLiteral("hidden_count")).arg(kpis.value(QStringLiteral("hidden")).toInt());
    }
    QString gate = m_snapshot.value(QStringLiteral("gate")).toString();
    int fail = kpis.value(QStringLiteral("fail")).toInt();
    int warn = kpis.value(QStringLiteral("warn")).toInt();
    int pass = kpis.value(QStringLiteral("pass")).toInt();
    if (m_currentPage == QLatin1String("security") || m_currentPage == QLatin1String("performance")
        || m_currentPage == QLatin1String("drivers")) {
        const QVariantMap module = moduleMap(m_currentPage);
        gate = module.value(QStringLiteral("gate")).toString();
        fail = module.value(QStringLiteral("fail")).toInt();
        warn = module.value(QStringLiteral("warn")).toInt();
        pass = module.value(QStringLiteral("pass")).toInt();
    }
    return QStringLiteral("%1  ·  FAIL %2  ·  WARN %3  ·  PASS %4")
        .arg(gateLabel(gate))
        .arg(fail)
        .arg(warn)
        .arg(pass);
}

void PanelController::refreshSelection()
{
    if (m_selectedFinding.isEmpty()) {
        return;
    }
    const QString module = m_selectedFinding.value(QStringLiteral("module")).toString();
    const QString id = m_selectedFinding.value(QStringLiteral("id")).toString();
    m_selectedFinding.clear();
    selectFinding(module, id);
}

QString PanelController::findingTitle(const QString &id) const
{
    const QVariantList rows = sourceFindings() + hiddenFindings();
    for (const QVariant &item : rows) {
        const QVariantMap row = item.toMap();
        if (row.value(QStringLiteral("id")).toString() == id) {
            return row.value(QStringLiteral("title")).toString();
        }
    }
    return QString();
}

QString PanelController::qdbusBinary() const
{
    const QString six = QStandardPaths::findExecutable(QStringLiteral("qdbus6"));
    if (!six.isEmpty()) {
        return six;
    }
    return QStandardPaths::findExecutable(QStringLiteral("qdbus"));
}

QString PanelController::plasmaEval(const QString &script) const
{
    const QString qdbus = qdbusBinary();
    if (qdbus.isEmpty()) {
        return QString();
    }
    QProcess proc;
    proc.start(qdbus,
               {QStringLiteral("org.kde.plasmashell"),
                QStringLiteral("/PlasmaShell"),
                QStringLiteral("org.kde.PlasmaShell.evaluateScript"),
                script});
    if (!proc.waitForFinished(4000)) {
        proc.kill();
        return QString();
    }
    return QString::fromUtf8(proc.readAllStandardOutput()).trimmed();
}

QString knightSourcePath()
{
    const QStringList candidates = {
        QDir::home().filePath(QStringLiteral(".local/share/plasma/plasmoids/org.preceptor.knight")),
        QStringLiteral("/usr/share/plasma/plasmoids/org.preceptor.knight"),
        QStringLiteral("/usr/local/share/plasma/plasmoids/org.preceptor.knight"),
        QDir(QCoreApplication::applicationDirPath())
            .absoluteFilePath(QStringLiteral("../../preceptor-cve-center/plasmoid/org.preceptor.knight")),
        QDir(QCoreApplication::applicationDirPath())
            .absoluteFilePath(QStringLiteral("../../../preceptor-cve-center/plasmoid/org.preceptor.knight")),
    };
    for (const QString &candidate : candidates) {
        const QString cleaned = QDir::cleanPath(candidate);
        if (QFileInfo::exists(QDir(cleaned).filePath(QStringLiteral("metadata.json")))) {
            return cleaned;
        }
    }
    return QString();
}

void PanelController::refreshKnight()
{
    QVariantMap status;
    const bool plasma = !qdbusBinary().isEmpty()
        && !plasmaEval(QStringLiteral("print(desktops().length)")).isEmpty();
    const QString source = knightSourcePath();
    const bool widget = QFileInfo::exists(
                            QStringLiteral("/usr/share/plasma/plasmoids/org.preceptor.knight/metadata.json"))
        || QFileInfo::exists(QDir::home().filePath(
            QStringLiteral(".local/share/plasma/plasmoids/org.preceptor.knight/metadata.json")));
    status.insert(QStringLiteral("plasma"), plasma);
    status.insert(QStringLiteral("installed"), widget);
    status.insert(QStringLiteral("source"), source);
    status.insert(QStringLiteral("available"), plasma && widget);
    int count = 0;
    if (plasma && widget) {
        const QString raw = plasmaEval(QStringLiteral(
            "var n=0; var ds=desktops(); for (var i=0;i<ds.length;i++){ var ws=ds[i].widgets();"
            " for (var j=0;j<ws.length;j++){ if (ws[j].type==='org.preceptor.knight') n++; } }"
            " var ps=panels(); for (var p=0;p<ps.length;p++){ var pw=ps[p].widgets();"
            " for (var k=0;k<pw.length;k++){ if (pw[k].type==='org.preceptor.knight') n++; } } print(n);"));
        count = raw.toInt();
    }
    status.insert(QStringLiteral("instances"), count);
    status.insert(QStringLiteral("visible"), count > 0);
    m_knightStatus = status;
    emit knightChanged();
}

void PanelController::installKnight()
{
    const QString source = knightSourcePath();
    const QString tool = QStandardPaths::findExecutable(QStringLiteral("kpackagetool6"));
    if (source.isEmpty() || tool.isEmpty()) {
        setErrorText(t(QStringLiteral("knight_install_fail")));
        return;
    }
    QProcess proc;
    proc.start(tool,
               {QStringLiteral("--type"),
                QStringLiteral("Plasma/Applet"),
                QStringLiteral("--upgrade"),
                source});
    if (!proc.waitForFinished(15000) || proc.exitCode() != 0) {
        proc.start(tool,
                   {QStringLiteral("--type"),
                    QStringLiteral("Plasma/Applet"),
                    QStringLiteral("--install"),
                    source});
        if (!proc.waitForFinished(15000) || proc.exitCode() != 0) {
            setErrorText(t(QStringLiteral("knight_install_fail")));
            return;
        }
    }
    setStatusText(t(QStringLiteral("knight_install_ok")));
    refreshKnight();
}

void PanelController::persistKnightVisible(bool visible)
{
    setPref(QStringLiteral("knight_visible"), visible ? QStringLiteral("true") : QStringLiteral("false"));
}

void PanelController::setKnightVisible(bool visible)
{
    if (!m_knightStatus.value(QStringLiteral("available")).toBool()) {
        setErrorText(t(QStringLiteral("knight_missing")));
        return;
    }
    if (visible) {
        plasmaEval(QStringLiteral(
            "var has=false; var ds=desktops(); for (var i=0;i<ds.length;i++){ var ws=ds[i].widgets();"
            " for (var j=0;j<ws.length;j++){ if (ws[j].type==='org.preceptor.knight') has=true; } }"
            " if (!has && ds.length>0) ds[0].addWidget('org.preceptor.knight'); print(has ? 1 : 0);"));
    } else {
        plasmaEval(QStringLiteral(
            "var ds=desktops(); for (var i=0;i<ds.length;i++){ var ws=ds[i].widgets();"
            " for (var j=ws.length-1;j>=0;j--){ if (ws[j].type==='org.preceptor.knight') ws[j].remove(); } }"
            " var ps=panels(); for (var p=0;p<ps.length;p++){ var pw=ps[p].widgets();"
            " for (var k=pw.length-1;k>=0;k--){ if (pw[k].type==='org.preceptor.knight') pw[k].remove(); } } print(0);"));
    }
    persistKnightVisible(visible);
    refreshKnight();
}
