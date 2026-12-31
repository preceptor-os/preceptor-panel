#include "panelcontroller.h"

#include <QCoreApplication>
#include <QDir>
#include <QFileInfo>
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
            }
        }
    });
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
        {QStringLiteral("nav_performance"), QStringLiteral("Desempenho")},
        {QStringLiteral("nav_drivers"), QStringLiteral("Drivers")},
        {QStringLiteral("nav_hidden"), QStringLiteral("Ocultos")},
        {QStringLiteral("locale_btn"), QStringLiteral("English")},
        {QStringLiteral("scan_all"), QStringLiteral("Varrer tudo")},
        {QStringLiteral("scan"), QStringLiteral("Varrer")},
        {QStringLiteral("hide"), QStringLiteral("Ocultar")},
        {QStringLiteral("unhide"), QStringLiteral("Reexibir")},
        {QStringLiteral("close"), QStringLiteral("Fechar")},
        {QStringLiteral("cancel"), QStringLiteral("Cancelar")},
        {QStringLiteral("confirm_hide"), QStringLiteral("Ocultar achado")},
        {QStringLiteral("hide_title"), QStringLiteral("Ocultar este achado")},
        {QStringLiteral("hide_body"), QStringLiteral("O gate e os KPIs passam a ignorar o achado até você reexibi-lo.")},
        {QStringLiteral("hide_reason"), QStringLiteral("Motivo")},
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
    };
    static const QVariantMap en = {
        {QStringLiteral("window_title"), QStringLiteral("Preceptor OS — Panel")},
        {QStringLiteral("eyebrow"), QStringLiteral("PRECEPTOR OS")},
        {QStringLiteral("search_ph"), QStringLiteral("Search categories and findings")},
        {QStringLiteral("nav_overview"), QStringLiteral("Overview")},
        {QStringLiteral("nav_security"), QStringLiteral("Security")},
        {QStringLiteral("nav_performance"), QStringLiteral("Performance")},
        {QStringLiteral("nav_drivers"), QStringLiteral("Drivers")},
        {QStringLiteral("nav_hidden"), QStringLiteral("Hidden")},
        {QStringLiteral("locale_btn"), QStringLiteral("Português")},
        {QStringLiteral("scan_all"), QStringLiteral("Scan all")},
        {QStringLiteral("scan"), QStringLiteral("Scan")},
        {QStringLiteral("hide"), QStringLiteral("Hide")},
        {QStringLiteral("unhide"), QStringLiteral("Unhide")},
        {QStringLiteral("close"), QStringLiteral("Close")},
        {QStringLiteral("cancel"), QStringLiteral("Cancel")},
        {QStringLiteral("confirm_hide"), QStringLiteral("Hide finding")},
        {QStringLiteral("hide_title"), QStringLiteral("Hide this finding")},
        {QStringLiteral("hide_body"), QStringLiteral("The gate and KPIs ignore this finding until you unhide it.")},
        {QStringLiteral("hide_reason"), QStringLiteral("Reason")},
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
    loadSnapshot();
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
        }
    };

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
        {QStringLiteral("performance"), t(QStringLiteral("nav_performance"))},
        {QStringLiteral("drivers"), t(QStringLiteral("nav_drivers"))},
        {QStringLiteral("hidden"), t(QStringLiteral("nav_hidden"))},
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
        } else if (def.first == QLatin1String("performance")) {
            icon = QStringLiteral("speedometer");
        } else if (def.first == QLatin1String("drivers")) {
            icon = QStringLiteral("drive-harddisk");
        } else if (def.first == QLatin1String("hidden")) {
            icon = QStringLiteral("view-hidden");
        }
        row.insert(QStringLiteral("icon"), icon);
        QString gate;
        if (def.first == QLatin1String("overview")) {
            gate = m_snapshot.value(QStringLiteral("gate")).toString();
        } else if (def.first != QLatin1String("hidden")) {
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
    if (m_currentPage == QLatin1String("performance")) {
        return t(QStringLiteral("nav_performance"));
    }
    if (m_currentPage == QLatin1String("drivers")) {
        return t(QStringLiteral("nav_drivers"));
    }
    if (m_currentPage == QLatin1String("hidden")) {
        return t(QStringLiteral("nav_hidden"));
    }
    return t(QStringLiteral("nav_overview"));
}

QString PanelController::pageSubtitle() const
{
    if (!hasSnapshot()) {
        return t(QStringLiteral("subtitle_wait"));
    }
    const QVariantMap kpis = m_snapshot.value(QStringLiteral("kpis")).toMap();
    if (m_currentPage == QLatin1String("hidden")) {
        return t(QStringLiteral("hidden_count")).arg(kpis.value(QStringLiteral("hidden")).toInt());
    }
    QString gate = m_snapshot.value(QStringLiteral("gate")).toString();
    int fail = kpis.value(QStringLiteral("fail")).toInt();
    int warn = kpis.value(QStringLiteral("warn")).toInt();
    int pass = kpis.value(QStringLiteral("pass")).toInt();
    if (m_currentPage != QLatin1String("overview")) {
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
