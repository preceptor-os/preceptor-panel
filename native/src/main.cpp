#include "panelcontroller.h"

#include <QCommandLineParser>
#include <QDir>
#include <QGuiApplication>
#include <QIcon>
#include <QPalette>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickWindow>
#include <QTimer>
#include <QColor>
#include <QMetaObject>
#include <QVariant>
#include <functional>
#include <memory>

namespace {

void applyPalette(QGuiApplication &app)
{
    QPalette pal = app.palette();
    pal.setColor(QPalette::Window, QColor(QStringLiteral("#171A20")));
    pal.setColor(QPalette::WindowText, QColor(QStringLiteral("#ECEAE4")));
    pal.setColor(QPalette::Base, QColor(QStringLiteral("#11141B")));
    pal.setColor(QPalette::AlternateBase, QColor(QStringLiteral("#1D222D")));
    pal.setColor(QPalette::Text, QColor(QStringLiteral("#ECEAE4")));
    pal.setColor(QPalette::Button, QColor(QStringLiteral("#262C3A")));
    pal.setColor(QPalette::ButtonText, QColor(QStringLiteral("#F1F5F9")));
    pal.setColor(QPalette::Highlight, QColor(QStringLiteral("#D11F2C")));
    pal.setColor(QPalette::HighlightedText, QColor(QStringLiteral("#FFFFFF")));
    pal.setColor(QPalette::PlaceholderText, QColor(QStringLiteral("#94A0B4")));
    app.setPalette(pal);
}

bool saveShot(QQuickWindow *window, const QString &path)
{
    if (!window) {
        return false;
    }
    const QImage image = window->grabWindow();
    return !image.isNull() && image.save(path);
}

} // namespace

int main(int argc, char *argv[])
{
    qputenv("QT_QUICK_CONTROLS_STYLE", "org.kde.desktop");

    QGuiApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("preceptor-panel"));
    app.setOrganizationName(QStringLiteral("Preceptor OS"));
    app.setDesktopFileName(QStringLiteral("preceptor-panel"));
    app.setWindowIcon(QIcon(QStringLiteral(":/preceptor-panel.png")));
    applyPalette(app);

    QCommandLineParser parser;
    parser.setApplicationDescription(QStringLiteral("Preceptor Panel"));
    parser.addHelpOption();
    QCommandLineOption shotsOption(QStringList{QStringLiteral("verify-shots")},
                                   QStringLiteral("Run scan/hide/locale verification and write screenshots."),
                                   QStringLiteral("dir"));
    parser.addOption(shotsOption);
    parser.process(app);

    PanelController panel;
    QQmlApplicationEngine engine;
    engine.rootContext()->setContextProperty(QStringLiteral("panel"), &panel);
    engine.loadFromModule("PreceptorPanel", "Main");
    if (engine.rootObjects().isEmpty()) {
        return 1;
    }

    auto *window = qobject_cast<QQuickWindow *>(engine.rootObjects().constFirst());
    panel.loadSnapshot();

    const QString shotsDir = parser.value(shotsOption);
    if (shotsDir.isEmpty()) {
        QObject::connect(&panel, &PanelController::snapshotFinished, &panel, [&panel](bool) {
            static bool scanned = false;
            if (!scanned) {
                scanned = true;
                panel.scanAll();
            }
        });
        return app.exec();
    }

    QDir().mkpath(shotsDir);
    const QString hideId = QStringLiteral("ELEC-EOL-ANTIGRAVITY-IDE--LEGADO");
    auto step = std::make_shared<int>(0);

    auto grabLater = [window, shotsDir](const QString &name, const std::function<void()> &next) {
        QTimer::singleShot(450, [window, shotsDir, name, next]() {
            saveShot(window, QDir(shotsDir).filePath(name));
            next();
        });
    };

    QObject::connect(&panel, &PanelController::snapshotFinished, &app, [&](bool ok) {
        if (*step == 0) {
            *step = 1;
            panel.scanAll();
            if (!ok) {
                return;
            }
        }
    });

    auto openHideDialog = [window, hideId, &panel]() {
        QObject *dialog = window ? window->findChild<QObject *>(QStringLiteral("hideDialog")) : nullptr;
        if (!dialog) {
            return false;
        }
        const QString title = panel.findingTitle(hideId);
        return QMetaObject::invokeMethod(dialog,
                                         "openFor",
                                         Q_ARG(QVariant, QStringLiteral("security")),
                                         Q_ARG(QVariant, hideId),
                                         Q_ARG(QVariant, title));
    };

    auto closeHideDialog = [window]() {
        QObject *dialog = window ? window->findChild<QObject *>(QStringLiteral("hideDialog")) : nullptr;
        if (dialog) {
            QMetaObject::invokeMethod(dialog, "close");
        }
    };

    QObject::connect(&panel, &PanelController::scanFinished, &app, [&](bool ok) {
        if (*step != 1) {
            return;
        }
        if (!ok) {
            app.exit(2);
            return;
        }
        *step = 2;
        grabLater(QStringLiteral("settings-menu.png"), [&]() {
            panel.selectFinding(QStringLiteral("security"), hideId);
            *step = 20;
            grabLater(QStringLiteral("settings-finding.png"), [&]() {
                if (!openHideDialog()) {
                    app.exit(9);
                    return;
                }
                *step = 21;
                grabLater(QStringLiteral("settings-hide-dialog.png"), [&]() {
                    closeHideDialog();
                    *step = 3;
                    panel.hideFinding(QStringLiteral("security"), hideId, QStringLiteral("vendor_wait"));
                });
            });
        });
    });

    QObject::connect(&panel, &PanelController::hideFinished, &app, [&](bool ok) {
        if (*step != 3) {
            return;
        }
        if (!ok) {
            app.exit(3);
            return;
        }
        *step = 4;
    });

    QObject::connect(&panel, &PanelController::snapshotFinished, &app, [&](bool ok) {
        if (*step == 4) {
            if (!ok) {
                app.exit(4);
                return;
            }
            panel.setCurrentPage(QStringLiteral("hidden"));
            *step = 5;
            grabLater(QStringLiteral("settings-hidden.png"), [&]() {
                panel.setCurrentPage(QStringLiteral("overview"));
                *step = 6;
                grabLater(QStringLiteral("settings-gate-after-hide.png"), [&]() {
                    *step = 7;
                    panel.unhideFinding(QStringLiteral("security"), hideId);
                });
            });
        } else if (*step == 9) {
            const QString title = panel.findingTitle(hideId);
            const bool hasLegacy = title.contains(QStringLiteral("legacy"), Qt::CaseInsensitive);
            const bool hasLegado = title.contains(QStringLiteral("legado"), Qt::CaseInsensitive);
            fprintf(stdout, "EN_TITLE=%s\n", qPrintable(title));
            fprintf(stdout, "EN_HAS_LEGACY=%d\n", hasLegacy ? 1 : 0);
            fprintf(stdout, "EN_HAS_LEGADO=%d\n", hasLegado ? 1 : 0);
            fflush(stdout);
            app.exit((hasLegacy && !hasLegado) ? 0 : 6);
        }
    });

    QObject::connect(&panel, &PanelController::unhideFinished, &app, [&](bool ok) {
        if (*step != 7) {
            return;
        }
        if (!ok) {
            app.exit(7);
            return;
        }
        *step = 8;
    });

    QObject::connect(&panel, &PanelController::snapshotFinished, &app, [&](bool ok) {
        if (*step != 8) {
            return;
        }
        if (!ok) {
            app.exit(5);
            return;
        }
        panel.setCurrentPage(QStringLiteral("overview"));
        *step = 22;
        grabLater(QStringLiteral("settings-unhide.png"), [&]() {
            panel.setCurrentPage(QStringLiteral("updates"));
            *step = 23;
            grabLater(QStringLiteral("updates.png"), [&]() {
                panel.setCurrentPage(QStringLiteral("performance"));
                QTimer::singleShot(1400, [&]() {
                grabLater(QStringLiteral("performance.png"), [&]() {
                panel.setCurrentPage(QStringLiteral("drivers"));
                grabLater(QStringLiteral("drivers.png"), [&]() {
                panel.setCurrentPage(QStringLiteral("knight"));
                *step = 24;
                grabLater(QStringLiteral("knight.png"), [&]() {
                    panel.setCurrentPage(QStringLiteral("settings"));
                    *step = 25;
                    grabLater(QStringLiteral("settings.png"), [&]() {
                        *step = 9;
                        panel.setLocale(QStringLiteral("en"));
                    });
                });
                });
                });
                });
            });
        });
    });

    QTimer::singleShot(180000, &app, [&]() { app.exit(8); });
    return app.exec();
}
