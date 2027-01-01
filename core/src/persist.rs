use std::env;
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::path::{Path, PathBuf};

use crate::error::{CoreError, Result};
use crate::model::{HiddenEntry, HiddenFile, LastScan};

pub const HIDDEN_REASONS: [&str; 4] = ["vendor_wait", "accepted", "deferred", "false_positive"];
pub const MODULES: [&str; 3] = ["security", "performance", "drivers"];

pub fn config_dir() -> Result<PathBuf> {
    if let Ok(xdg) = env::var("XDG_CONFIG_HOME") {
        if !xdg.trim().is_empty() {
            return Ok(PathBuf::from(xdg).join("preceptor-panel"));
        }
    }
    let home = env::var_os("HOME")
        .map(PathBuf::from)
        .ok_or_else(|| CoreError::msg("HOME is not set"))?;
    Ok(home.join(".config").join("preceptor-panel"))
}

pub fn hidden_path() -> Result<PathBuf> {
    Ok(config_dir()?.join("hidden.json"))
}

pub fn last_scan_path() -> Result<PathBuf> {
    Ok(config_dir()?.join("last-scan.json"))
}

fn ensure_dir(dir: &Path) -> Result<()> {
    fs::create_dir_all(dir)?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(dir, fs::Permissions::from_mode(0o700))?;
    }
    Ok(())
}

pub(crate) fn write_private(path: &Path, bytes: &[u8]) -> Result<()> {
    if let Some(parent) = path.parent() {
        ensure_dir(parent)?;
    }
    let tmp = path.with_extension("json.tmp");
    {
        let mut opts = OpenOptions::new();
        opts.write(true).create(true).truncate(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            opts.mode(0o600);
        }
        let mut file = opts.open(&tmp)?;
        file.write_all(bytes)?;
        file.sync_all()?;
    }
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(&tmp, fs::Permissions::from_mode(0o600))?;
    }
    fs::rename(&tmp, path)?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(path, fs::Permissions::from_mode(0o600))?;
    }
    Ok(())
}

pub fn load_hidden() -> Result<HiddenFile> {
    let path = hidden_path()?;
    if !path.exists() {
        return Ok(HiddenFile::default());
    }
    let text = fs::read_to_string(&path)?;
    if text.trim().is_empty() {
        return Ok(HiddenFile::default());
    }
    let parsed: HiddenFile = serde_json::from_str(&text)?;
    Ok(parsed)
}

pub fn save_hidden(file: &HiddenFile) -> Result<()> {
    let path = hidden_path()?;
    let bytes = serde_json::to_vec_pretty(file)?;
    write_private(&path, &bytes)
}

pub fn validate_module(module: &str) -> Result<()> {
    if MODULES.contains(&module) {
        Ok(())
    } else {
        Err(CoreError::msg(format!(
            "module refused: {module} (expected security|performance|drivers)"
        )))
    }
}

pub fn validate_reason(reason: &str) -> Result<()> {
    if HIDDEN_REASONS.contains(&reason) {
        Ok(())
    } else {
        Err(CoreError::msg(format!(
            "reason refused: {reason} (expected vendor_wait|accepted|deferred|false_positive)"
        )))
    }
}

pub fn hide_finding(module: &str, id: &str, reason: &str) -> Result<HiddenFile> {
    validate_module(module)?;
    validate_reason(reason)?;
    if id.trim().is_empty() {
        return Err(CoreError::msg("id is empty"));
    }
    let mut file = load_hidden()?;
    if let Some(existing) = file
        .hidden
        .iter_mut()
        .find(|item| item.module == module && item.id == id)
    {
        existing.reason = reason.to_string();
    } else {
        file.hidden.push(HiddenEntry {
            module: module.to_string(),
            id: id.to_string(),
            reason: reason.to_string(),
        });
    }
    save_hidden(&file)?;
    Ok(file)
}

pub fn unhide_finding(module: &str, id: &str) -> Result<HiddenFile> {
    validate_module(module)?;
    if id.trim().is_empty() {
        return Err(CoreError::msg("id is empty"));
    }
    let mut file = load_hidden()?;
    file.hidden
        .retain(|item| !(item.module == module && item.id == id));
    save_hidden(&file)?;
    Ok(file)
}

pub fn save_last_scan(scan: &LastScan) -> Result<()> {
    let path = last_scan_path()?;
    let bytes = serde_json::to_vec_pretty(scan)?;
    write_private(&path, &bytes)
}

pub fn load_last_scan() -> Result<LastScan> {
    let path = last_scan_path()?;
    if !path.exists() {
        return Err(CoreError::msg(
            "last-scan.json is missing; run scan first",
        ));
    }
    let text = fs::read_to_string(&path)?;
    let parsed: LastScan = serde_json::from_str(&text)?;
    Ok(parsed)
}

pub fn hidden_reason<'a>(file: &'a HiddenFile, module: &str, id: &str) -> Option<&'a str> {
    file.hidden
        .iter()
        .find(|item| item.module == module && item.id == id)
        .map(|item| item.reason.as_str())
}
