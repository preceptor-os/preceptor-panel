use std::env;
use std::fs;
use std::net::Ipv4Addr;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;

use regex::Regex;

#[derive(Clone, Copy)]
pub struct EngineSpec {
    pub module: &'static str,
    pub name: &'static str,
    pub env_key: &'static str,
    pub repo: &'static str,
}

pub const ENGINES: [EngineSpec; 3] = [
    EngineSpec {
        module: "security",
        name: "preceptor-cve-center",
        env_key: "PRECEPTOR_CVE_ENGINE",
        repo: "preceptor-cve-center",
    },
    EngineSpec {
        module: "performance",
        name: "preceptor-perf-center",
        env_key: "PRECEPTOR_PERF_ENGINE",
        repo: "preceptor-perf-center",
    },
    EngineSpec {
        module: "drivers",
        name: "preceptor-drivers",
        env_key: "PRECEPTOR_DRIVERS_ENGINE",
        repo: "preceptor-drivers",
    },
];

fn url_re() -> Option<&'static Regex> {
    static RE: OnceLock<Option<Regex>> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"^[A-Za-z][A-Za-z0-9+.-]*://").ok())
        .as_ref()
}

fn ipv4_re() -> Option<&'static Regex> {
    static RE: OnceLock<Option<Regex>> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b").ok())
        .as_ref()
}

pub fn looks_like_url(value: &str) -> bool {
    let text = value.trim();
    url_re().map(|re| re.is_match(text)).unwrap_or(false) || text.starts_with("//")
}

fn is_rfc1918(ip: Ipv4Addr) -> bool {
    let o = ip.octets();
    o[0] == 10 || (o[0] == 172 && (16..=31).contains(&o[1])) || (o[0] == 192 && o[1] == 168)
}

pub fn contains_rfc1918(value: &str) -> bool {
    let Some(re) = ipv4_re() else {
        return false;
    };
    for caps in re.captures_iter(value) {
        if let Some(m) = caps.get(1) {
            if let Ok(addr) = m.as_str().parse::<Ipv4Addr>() {
                if is_rfc1918(addr) {
                    return true;
                }
            }
        }
    }
    false
}

fn home_dir() -> Option<PathBuf> {
    env::var_os("HOME").map(PathBuf::from)
}

fn expand_local(value: &str) -> PathBuf {
    let trimmed = value.trim();
    if let Some(rest) = trimmed.strip_prefix("~/") {
        home_dir()
            .map(|h| h.join(rest))
            .unwrap_or_else(|| PathBuf::from(trimmed))
    } else if trimmed == "~" {
        home_dir().unwrap_or_else(|| PathBuf::from(trimmed))
    } else {
        PathBuf::from(trimmed)
    }
}

fn is_executable_file(path: &Path) -> bool {
    match fs::metadata(path) {
        Ok(meta) if meta.is_file() => {
            #[cfg(unix)]
            {
                use std::os::unix::fs::PermissionsExt;
                meta.permissions().mode() & 0o111 != 0
            }
            #[cfg(not(unix))]
            {
                true
            }
        }
        _ => false,
    }
}

pub fn validate_env_engine(value: &str) -> Option<PathBuf> {
    if value.trim().is_empty() {
        return None;
    }
    if looks_like_url(value) || contains_rfc1918(value) {
        return None;
    }
    let path = expand_local(value);
    if !path.is_absolute() {
        return None;
    }
    if contains_rfc1918(&path.to_string_lossy()) {
        return None;
    }
    if is_executable_file(&path) {
        Some(path)
    } else {
        None
    }
}

fn first_executable(candidates: &[PathBuf]) -> Option<PathBuf> {
    for candidate in candidates {
        let text = candidate.to_string_lossy();
        if looks_like_url(&text) || contains_rfc1918(&text) {
            continue;
        }
        if is_executable_file(candidate) {
            return Some(candidate.clone());
        }
    }
    None
}

fn looks_like_panel_root(dir: &Path) -> bool {
    dir.join("tests").join("fixtures").is_dir()
        && (dir.join("ui").is_dir() || dir.join("core").join("Cargo.toml").is_file())
}

pub fn panel_repo_root() -> PathBuf {
    let mut starts = Vec::new();
    if let Ok(exe) = env::current_exe() {
        if let Some(parent) = exe.parent() {
            starts.push(parent.to_path_buf());
        }
    }
    if let Ok(cwd) = env::current_dir() {
        starts.push(cwd);
    }
    for start in starts {
        for ancestor in start.ancestors() {
            if looks_like_panel_root(ancestor) {
                return ancestor.to_path_buf();
            }
            if ancestor.file_name().and_then(|n| n.to_str()) == Some("core") {
                if let Some(parent) = ancestor.parent() {
                    if looks_like_panel_root(parent) {
                        return parent.to_path_buf();
                    }
                }
            }
        }
    }
    env::current_dir().unwrap_or_else(|_| PathBuf::from("."))
}

fn which(name: &str) -> Option<PathBuf> {
    let path = env::var_os("PATH")?;
    for dir in env::split_paths(&path) {
        let candidate = dir.join(name);
        let text = candidate.to_string_lossy();
        if looks_like_url(&text) || contains_rfc1918(&text) {
            continue;
        }
        if is_executable_file(&candidate) {
            return Some(candidate);
        }
    }
    None
}

pub fn resolve_named_binary(name: &str, env_key: &str, repo_name: Option<&str>) -> Option<PathBuf> {
    if let Ok(env_val) = env::var(env_key) {
        if !env_val.trim().is_empty() {
            return validate_env_engine(&env_val);
        }
    }
    let root = panel_repo_root();
    let mut candidates = Vec::new();
    if let Some(repo) = repo_name {
        if let Some(parent) = root.parent() {
            candidates.push(parent.join(repo).join("target").join("release").join(name));
        }
    }
    candidates.push(PathBuf::from("/usr/bin").join(name));
    candidates.push(PathBuf::from("/usr/local/bin").join(name));
    if let Some(home) = home_dir() {
        candidates.push(home.join(".local").join("bin").join(name));
    }
    if let Some(found) = first_executable(&candidates) {
        return Some(found);
    }
    which(name)
}

pub fn resolve_engine(module: &str) -> Option<PathBuf> {
    ENGINES
        .iter()
        .find(|spec| spec.module == module)
        .and_then(|spec| resolve_named_binary(spec.name, spec.env_key, Some(spec.repo)))
}

pub fn cve_scan_argv(engine: &Path) -> Vec<String> {
    cve_scan_argv_mode(engine, false)
}

pub fn cve_scan_argv_mode(engine: &Path, offline: bool) -> Vec<String> {
    let mut argv = vec![
        engine.to_string_lossy().into_owned(),
        "scan".to_string(),
        "--json".to_string(),
    ];
    if offline {
        argv.push("--offline".to_string());
    }
    argv
}

pub fn resolve_dispatch() -> Option<PathBuf> {
    if let Ok(env_val) = env::var("PRECEPTOR_UPDATE_DISPATCH") {
        if !env_val.trim().is_empty() {
            return validate_env_engine(&env_val);
        }
    }
    let root = panel_repo_root();
    let mut candidates = Vec::new();
    if let Some(parent) = root.parent() {
        candidates.push(
            parent
                .join("preceptor-cve-center")
                .join("target")
                .join("release")
                .join("preceptor-update-dispatch"),
        );
        candidates.push(
            parent
                .join("preceptor-cve-center")
                .join("target")
                .join("debug")
                .join("preceptor-update-dispatch"),
        );
    }
    candidates.push(PathBuf::from("/usr/bin").join("preceptor-update-dispatch"));
    candidates.push(PathBuf::from("/usr/local/bin").join("preceptor-update-dispatch"));
    if let Some(home) = home_dir() {
        candidates.push(home.join(".local").join("bin").join("preceptor-update-dispatch"));
    }
    if let Some(found) = first_executable(&candidates) {
        return Some(found);
    }
    which("preceptor-update-dispatch")
}

pub fn perf_scan_argv(engine: &Path) -> Vec<String> {
    vec![
        engine.to_string_lossy().into_owned(),
        "scan".to_string(),
        "--json".to_string(),
    ]
}

pub fn drivers_scan_argv(engine: &Path, lang: &str) -> Vec<String> {
    vec![
        engine.to_string_lossy().into_owned(),
        "--offline".to_string(),
        "--json".to_string(),
        "--lang".to_string(),
        lang.to_string(),
        "scan".to_string(),
    ]
}

pub fn perf_plan_argv(engine: &Path) -> Vec<String> {
    vec![
        engine.to_string_lossy().into_owned(),
        "plan".to_string(),
        "--json".to_string(),
    ]
}

pub fn perf_apply_argv(engine: &Path) -> Vec<String> {
    vec![
        engine.to_string_lossy().into_owned(),
        "apply".to_string(),
        "--confirm".to_string(),
        "--json".to_string(),
    ]
}

pub fn perf_revert_argv(engine: &Path) -> Vec<String> {
    vec![
        engine.to_string_lossy().into_owned(),
        "revert".to_string(),
        "--confirm".to_string(),
        "--json".to_string(),
    ]
}

pub fn drivers_plan_argv(engine: &Path, lang: &str) -> Vec<String> {
    vec![
        engine.to_string_lossy().into_owned(),
        "--offline".to_string(),
        "--json".to_string(),
        "--lang".to_string(),
        lang.to_string(),
        "plan".to_string(),
    ]
}

pub fn drivers_apply_argv(engine: &Path, lang: &str) -> Vec<String> {
    vec![
        engine.to_string_lossy().into_owned(),
        "--offline".to_string(),
        "--json".to_string(),
        "--lang".to_string(),
        lang.to_string(),
        "apply".to_string(),
        "--yes".to_string(),
    ]
}
