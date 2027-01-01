#pragma once

#include <QObject>
#include <QProcess>
#include <QString>
#include <QStringList>
#include <QVariantList>
#include <QVariantMap>

class PanelController : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QString locale READ locale NOTIFY localeChanged)
    Q_PROPERTY(bool busy READ busy NOTIFY busyChanged)
    Q_PROPERTY(QString errorText READ errorText NOTIFY errorTextChanged)
    Q_PROPERTY(QString statusText READ statusText NOTIFY statusTextChanged)
    Q_PROPERTY(QString corePath READ corePath NOTIFY corePathChanged)
    Q_PROPERTY(QVariantMap snapshot READ snapshot NOTIFY snapshotChanged)
    Q_PROPERTY(QString currentPage READ currentPage WRITE setCurrentPage NOTIFY currentPageChanged)
    Q_PROPERTY(QString searchQuery READ searchQuery WRITE setSearchQuery NOTIFY searchQueryChanged)
    Q_PROPERTY(QVariantMap selectedFinding READ selectedFinding NOTIFY selectedFindingChanged)
    Q_PROPERTY(QVariantList categories READ categories NOTIFY viewChanged)
    Q_PROPERTY(QVariantList findings READ findings NOTIFY viewChanged)
    Q_PROPERTY(QVariantList hiddenFindings READ hiddenFindings NOTIFY viewChanged)
    Q_PROPERTY(QString pageTitle READ pageTitle NOTIFY viewChanged)
    Q_PROPERTY(QString pageSubtitle READ pageSubtitle NOTIFY viewChanged)
    Q_PROPERTY(bool hasSnapshot READ hasSnapshot NOTIFY snapshotChanged)
    Q_PROPERTY(QVariantMap prefs READ prefs NOTIFY prefsChanged)
    Q_PROPERTY(QVariantMap knightStatus READ knightStatus NOTIFY knightChanged)
    Q_PROPERTY(QString applyLog READ applyLog NOTIFY applyChanged)
    Q_PROPERTY(QString exportPath READ exportPath NOTIFY applyChanged)
    Q_PROPERTY(QVariantMap applyPreview READ applyPreview NOTIFY applyChanged)

public:
    explicit PanelController(QObject *parent = nullptr);

    QString locale() const { return m_locale; }
    bool busy() const { return m_busy; }
    QString errorText() const { return m_errorText; }
    QString statusText() const { return m_statusText; }
    QString corePath() const { return m_corePath; }
    QVariantMap snapshot() const { return m_snapshot; }
    QString currentPage() const { return m_currentPage; }
    QString searchQuery() const { return m_searchQuery; }
    QVariantMap selectedFinding() const { return m_selectedFinding; }
    QVariantList categories() const;
    QVariantList findings() const;
    QVariantList hiddenFindings() const;
    QString pageTitle() const;
    QString pageSubtitle() const;
    bool hasSnapshot() const { return !m_snapshot.isEmpty(); }
    QVariantMap prefs() const { return m_prefs; }
    QVariantMap knightStatus() const { return m_knightStatus; }
    QString applyLog() const { return m_applyLog; }
    QString exportPath() const { return m_exportPath; }
    QVariantMap applyPreview() const { return m_applyPreview; }

    void setCurrentPage(const QString &page);
    void setSearchQuery(const QString &query);

    Q_INVOKABLE QString t(const QString &key) const;
    Q_INVOKABLE QString reasonLabel(const QString &reason) const;
    Q_INVOKABLE void scanAll();
    Q_INVOKABLE void scanOffline();
    Q_INVOKABLE void scanSection();
    Q_INVOKABLE void toggleLocale();
    Q_INVOKABLE void setLocale(const QString &locale);
    Q_INVOKABLE void hideFinding(const QString &module, const QString &id, const QString &reason);
    Q_INVOKABLE void unhideFinding(const QString &module, const QString &id);
    Q_INVOKABLE void selectFinding(const QString &module, const QString &id);
    Q_INVOKABLE void clearSelection();
    Q_INVOKABLE QString gateLabel(const QString &gate) const;
    Q_INVOKABLE QString updateStateLabel(const QString &state) const;
    Q_INVOKABLE void loadSnapshot();
    Q_INVOKABLE void loadPrefs();
    Q_INVOKABLE void setPref(const QString &key, const QString &value);
    Q_INVOKABLE void previewApply(const QString &provider);
    Q_INVOKABLE void applyProvider(const QString &provider, const QString &planId);
    Q_INVOKABLE void previewModule(const QString &module);
    Q_INVOKABLE void applyModule(const QString &module);
    Q_INVOKABLE void revertPerformance();
    Q_INVOKABLE void exportSnapshot();
    Q_INVOKABLE void copyText(const QString &text);
    Q_INVOKABLE void refreshKnight();
    Q_INVOKABLE void installKnight();
    Q_INVOKABLE void setKnightVisible(bool visible);
    Q_INVOKABLE QString planPreview() const;

    QString findingTitle(const QString &id) const;

signals:
    void localeChanged();
    void busyChanged();
    void errorTextChanged();
    void statusTextChanged();
    void corePathChanged();
    void snapshotChanged();
    void currentPageChanged();
    void searchQueryChanged();
    void selectedFindingChanged();
    void viewChanged();
    void prefsChanged();
    void knightChanged();
    void applyChanged();
    void scanFinished(bool ok);
    void snapshotFinished(bool ok);
    void hideFinished(bool ok);
    void unhideFinished(bool ok);
    void applyFinished(bool ok);

private:
    enum class Job { None, Scan, Snapshot, Hide, Unhide, Export, Preview, Apply, PreviewModule, ApplyModule, RevertModule, Prefs, PrefsSet };

    QString resolveCore() const;
    void setBusy(bool busy);
    void setErrorText(const QString &text);
    void setStatusText(const QString &text);
    void runCore(Job job, const QStringList &args);
    void handleFinished(int exitCode, QProcess::ExitStatus status);
    bool applySnapshotJson(const QByteArray &bytes, QString *error);
    QVariantList sourceFindings() const;
    bool matchesQuery(const QVariantMap &row) const;
    bool categoryMatches(const QString &pageId, const QString &label) const;
    QVariantMap moduleMap(const QString &module) const;
    QString moduleGate(const QString &module) const;
    void refreshSelection();
    QString qdbusBinary() const;
    QString plasmaEval(const QString &script) const;
    void persistKnightVisible(bool visible);

    QProcess m_process;
    Job m_job = Job::None;
    QString m_locale = QStringLiteral("pt");
    bool m_busy = false;
    QString m_errorText;
    QString m_statusText;
    QString m_corePath;
    QVariantMap m_snapshot;
    QString m_currentPage = QStringLiteral("overview");
    QString m_searchQuery;
    QVariantMap m_selectedFinding;
    QVariantMap m_prefs;
    QVariantMap m_knightStatus;
    QVariantMap m_applyPreview;
    QString m_applyLog;
    QString m_exportPath;
    QString m_pendingProvider;
    bool m_reloadSnapshot = false;
};
