cmake_minimum_required(VERSION 3.16)
project(preceptor-panel LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(Qt6 REQUIRED COMPONENTS Core Gui Qml Quick)
find_package(KF6Kirigami REQUIRED)
qt_policy(SET QTP0001 NEW)

qt_add_executable(preceptor-panel
    src/main.cpp
    src/panelcontroller.cpp
    src/panelcontroller.h
)

qt_add_resources(preceptor-panel "branding"
    PREFIX "/"
    FILES preceptor-panel.png
)

set_source_files_properties(qml/Main.qml PROPERTIES QT_RESOURCE_ALIAS Main.qml)
set_source_files_properties(qml/Sidebar.qml PROPERTIES QT_RESOURCE_ALIAS Sidebar.qml)
set_source_files_properties(qml/ContentPane.qml PROPERTIES QT_RESOURCE_ALIAS ContentPane.qml)
set_source_files_properties(qml/FindingRow.qml PROPERTIES QT_RESOURCE_ALIAS FindingRow.qml)
set_source_files_properties(qml/FindingDetail.qml PROPERTIES QT_RESOURCE_ALIAS FindingDetail.qml)
set_source_files_properties(qml/HideDialog.qml PROPERTIES QT_RESOURCE_ALIAS HideDialog.qml)
set_source_files_properties(qml/KpiStrip.qml PROPERTIES QT_RESOURCE_ALIAS KpiStrip.qml)
set_source_files_properties(qml/UpdatesPane.qml PROPERTIES QT_RESOURCE_ALIAS UpdatesPane.qml)
set_source_files_properties(qml/KnightPane.qml PROPERTIES QT_RESOURCE_ALIAS KnightPane.qml)
set_source_files_properties(qml/SettingsPane.qml PROPERTIES QT_RESOURCE_ALIAS SettingsPane.qml)
set_source_files_properties(qml/ApplyDialog.qml PROPERTIES QT_RESOURCE_ALIAS ApplyDialog.qml)
set_source_files_properties(qml/ModuleApplyDialog.qml PROPERTIES QT_RESOURCE_ALIAS ModuleApplyDialog.qml)
set_source_files_properties(qml/PerformancePane.qml PROPERTIES QT_RESOURCE_ALIAS PerformancePane.qml)

qt_add_qml_module(preceptor-panel
    URI PreceptorPanel
    VERSION 1.0
    QML_FILES
        qml/Main.qml
        qml/Sidebar.qml
        qml/ContentPane.qml
        qml/FindingRow.qml
        qml/FindingDetail.qml
        qml/HideDialog.qml
        qml/KpiStrip.qml
        qml/UpdatesPane.qml
        qml/KnightPane.qml
        qml/SettingsPane.qml
        qml/ApplyDialog.qml
        qml/ModuleApplyDialog.qml
        qml/PerformancePane.qml
)

target_include_directories(preceptor-panel PRIVATE src)
target_link_libraries(preceptor-panel PRIVATE
    Qt6::Core
    Qt6::Gui
    Qt6::Qml
    Qt6::Quick
    KF6::Kirigami
)
