mod common;

use preceptor_panel_core::snapshot::build_snapshot;

use common::{empty_hidden, templar_scans};

const PT_TOKENS: [&str; 4] = [
    "legado",
    "Remover /opt/antigravity-ide",
    "motor Electron EOL",
    "exposto",
];

fn cve_blob(snap: &preceptor_panel_core::Snapshot) -> String {
    snap.findings
        .iter()
        .chain(snap.hidden.iter())
        .filter(|row| row.module == "security")
        .map(|row| format!("{} {} {}", row.title, row.detail, row.recommendation))
        .collect::<Vec<_>>()
        .join("\n")
}

#[test]
fn en_snapshot_cve_findings_have_no_portuguese_tokens() {
    let (cve, perf, drivers) = templar_scans();
    let snap = build_snapshot(cve, perf, drivers, &empty_hidden(), "en");
    let blob = cve_blob(&snap);
    for token in PT_TOKENS {
        assert!(
            !blob.contains(token),
            "EN CVE snapshot still contains {token:?}"
        );
    }
}

#[test]
fn pt_snapshot_keeps_portuguese_cve_tokens() {
    let (cve, perf, drivers) = templar_scans();
    let snap = build_snapshot(cve, perf, drivers, &empty_hidden(), "pt");
    let blob = cve_blob(&snap);
    for token in PT_TOKENS {
        assert!(
            blob.contains(token),
            "PT CVE snapshot lost {token:?}"
        );
    }
}
