use std::fs;

use serde::{Deserialize, Serialize};

use crate::error::{CoreError, Result};
use crate::persist::{config_dir, write_private};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PanelPrefs {
    #[serde(default = "default_locale")]
    pub locale: String,
    #[serde(default)]
    pub knight_visible: bool,
    #[serde(default)]
    pub knight_autostart: bool,
    #[serde(default = "default_true")]
    pub knight_animations: bool,
    #[serde(default = "default_true")]
    pub knight_notifications: bool,
    #[serde(default = "default_true")]
    pub notifications: bool,
    #[serde(default = "default_perf_mode")]
    pub perf_mode: String,
}

fn default_locale() -> String {
    "pt".to_string()
}

fn default_true() -> bool {
    true
}

fn default_perf_mode() -> String {
    "work".to_string()
}

pub fn canon_perf_mode(value: &str) -> Result<String> {
    match value.trim().to_ascii_lowercase().as_str() {
        "work" | "trabalho" => Ok("work".to_string()),
        "game" | "jogo" => Ok("game".to_string()),
        "battery" | "bateria" => Ok("battery".to_string()),
        other => Err(CoreError::msg(format!(
            "perf mode refused: {other} (expected work|game|battery)"
        ))),
    }
}

impl Default for PanelPrefs {
    fn default() -> Self {
        Self {
            locale: default_locale(),
            knight_visible: false,
            knight_autostart: false,
            knight_animations: true,
            knight_notifications: true,
            notifications: true,
            perf_mode: default_perf_mode(),
        }
    }
}

pub fn prefs_path() -> Result<std::path::PathBuf> {
    Ok(config_dir()?.join("prefs.json"))
}

pub fn load_prefs() -> Result<PanelPrefs> {
    let path = prefs_path()?;
    if !path.exists() {
        return Ok(PanelPrefs::default());
    }
    let text = fs::read_to_string(&path)?;
    if text.trim().is_empty() {
        return Ok(PanelPrefs::default());
    }
    let parsed: PanelPrefs = serde_json::from_str(&text)?;
    Ok(parsed)
}

pub fn save_prefs(prefs: &PanelPrefs) -> Result<PanelPrefs> {
    let path = prefs_path()?;
    let bytes = serde_json::to_vec_pretty(prefs)?;
    write_private(&path, &bytes)?;
    Ok(prefs.clone())
}

pub fn set_pref(key: &str, value: &str) -> Result<PanelPrefs> {
    let mut prefs = load_prefs()?;
    match key {
        "locale" => {
            prefs.locale = if value.trim().to_ascii_lowercase().starts_with("en") {
                "en".to_string()
            } else {
                "pt".to_string()
            };
        }
        "knight_visible" => prefs.knight_visible = parse_bool(value)?,
        "knight_autostart" => prefs.knight_autostart = parse_bool(value)?,
        "knight_animations" => prefs.knight_animations = parse_bool(value)?,
        "knight_notifications" => prefs.knight_notifications = parse_bool(value)?,
        "notifications" => prefs.notifications = parse_bool(value)?,
        "perf_mode" => prefs.perf_mode = canon_perf_mode(value)?,
        other => {
            return Err(CoreError::msg(format!("pref refused: {other}")));
        }
    }
    save_prefs(&prefs)
}

fn parse_bool(value: &str) -> Result<bool> {
    match value.trim().to_ascii_lowercase().as_str() {
        "1" | "true" | "yes" | "on" => Ok(true),
        "0" | "false" | "no" | "off" => Ok(false),
        other => Err(CoreError::msg(format!("boolean refused: {other}"))),
    }
}
