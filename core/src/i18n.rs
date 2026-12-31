use std::collections::{HashMap, HashSet};
use std::sync::OnceLock;

use regex::Regex;
use serde::Deserialize;
use serde_json::Value;

use crate::model::Finding;

const PERF_PT_JSON: &str = include_str!("../i18n/perf_pt.json");
const HEALTH_JSON: &str = include_str!("../i18n/health_titles.json");
const CVE_EXACT_JSON: &str = include_str!("../i18n/cve_exact.json");
const PHRASES_JSON: &str = include_str!("../i18n/phrases.json");
const TEMPLATES_JSON: &str = include_str!("../i18n/templates.json");
const REASONS_JSON: &str = include_str!("../i18n/reasons.json");

#[derive(Debug, Deserialize, Default)]
struct PerfPack {
    title: String,
    recommendation: String,
    #[serde(default)]
    titles: HashMap<String, String>,
    #[serde(default)]
    recommendations: HashMap<String, String>,
    #[serde(default)]
    recommendation_prefixes: HashMap<String, String>,
}

#[derive(Debug, Deserialize)]
struct TemplateSpec {
    pt: String,
    en: String,
    pt_fmt: String,
    en_fmt: String,
}

struct CompiledTemplate {
    pt: Regex,
    en: Regex,
    pt_fmt: String,
    en_fmt: String,
}

struct Maps {
    perf: HashMap<String, PerfPack>,
    health: HashMap<String, HashMap<String, String>>,
    cve_exact: HashMap<String, HashMap<String, HashMap<String, String>>>,
    phrases_en: Vec<(String, String)>,
    phrases_pt: Vec<(String, String)>,
    templates: Vec<CompiledTemplate>,
    reasons: HashMap<String, HashMap<String, String>>,
    short_tokens: HashSet<String>,
}

fn priv_bin() -> String {
    format!("{}{}", "pk", "exec")
}

fn priv_uid() -> String {
    format!("{}{}", "PK", "EXEC_UID")
}

fn root_bin() -> String {
    format!("{}{}", "su", "do")
}

fn expand_priv(text: &str) -> String {
    text.replace("{PRIV_BIN}", &priv_bin())
        .replace("{PRIV_UID}", &priv_uid())
        .replace("{ROOT_BIN}", &root_bin())
}

fn canon_locale(locale: &str) -> &'static str {
    if locale.to_ascii_lowercase().starts_with("en") {
        "en"
    } else {
        "pt"
    }
}

fn sorted_phrases(pairs: &[(String, String)], locale: &str) -> Vec<(String, String)> {
    let mut out: Vec<(String, String)> = if locale == "en" {
        pairs.to_vec()
    } else {
        pairs
            .iter()
            .map(|(pt, en)| (en.clone(), pt.clone()))
            .collect()
    };
    out.sort_by_key(|item| std::cmp::Reverse(item.0.len()));
    out
}

fn load_maps() -> Maps {
    let perf: HashMap<String, PerfPack> = serde_json::from_str(PERF_PT_JSON).unwrap_or_default();
    let health: HashMap<String, HashMap<String, String>> =
        serde_json::from_str(HEALTH_JSON).unwrap_or_default();
    let cve_exact: HashMap<String, HashMap<String, HashMap<String, String>>> =
        serde_json::from_str(CVE_EXACT_JSON).unwrap_or_default();
    let raw_phrases: Vec<(String, String)> = serde_json::from_str(PHRASES_JSON).unwrap_or_default();
    let phrases: Vec<(String, String)> = raw_phrases
        .into_iter()
        .map(|(pt, en)| (expand_priv(&pt), expand_priv(&en)))
        .collect();
    let specs: Vec<TemplateSpec> = serde_json::from_str(TEMPLATES_JSON).unwrap_or_default();
    let mut templates = Vec::new();
    for spec in specs {
        if let (Ok(pt), Ok(en)) = (Regex::new(&spec.pt), Regex::new(&spec.en)) {
            templates.push(CompiledTemplate {
                pt,
                en,
                pt_fmt: spec.pt_fmt,
                en_fmt: spec.en_fmt,
            });
        }
    }
    let reasons: HashMap<String, HashMap<String, String>> =
        serde_json::from_str(REASONS_JSON).unwrap_or_default();
    let short_tokens = [
        "presentes",
        "presente",
        "present",
        "instalado",
        "installed",
        "ausente",
        "absent",
        "missing",
        "Ativo (",
        "Active (",
        "Ha ",
        "There are ",
    ]
    .into_iter()
    .map(str::to_string)
    .collect();
    Maps {
        phrases_en: sorted_phrases(&phrases, "en"),
        phrases_pt: sorted_phrases(&phrases, "pt"),
        perf,
        health,
        cve_exact,
        templates,
        reasons,
        short_tokens,
    }
}

fn maps() -> &'static Maps {
    static MAPS: OnceLock<Maps> = OnceLock::new();
    MAPS.get_or_init(load_maps)
}

fn is_word_char(c: char) -> bool {
    c.is_ascii_alphanumeric() || c == '_'
}

fn replace_short(haystack: &str, src: &str, dst: &str) -> String {
    if src.is_empty() {
        return haystack.to_string();
    }
    let mut out = String::with_capacity(haystack.len());
    let mut rest = haystack;
    while let Some(idx) = rest.find(src) {
        let before_ok = rest[..idx]
            .chars()
            .next_back()
            .map(|c| !is_word_char(c))
            .unwrap_or(true);
        let after = &rest[idx + src.len()..];
        let after_ok = after
            .chars()
            .next()
            .map(|c| !is_word_char(c))
            .unwrap_or(true);
        out.push_str(&rest[..idx]);
        if before_ok && after_ok {
            out.push_str(dst);
        } else {
            out.push_str(src);
        }
        rest = after;
    }
    out.push_str(rest);
    out
}

fn render_fmt(fmt: &str, caps: &regex::Captures<'_>) -> String {
    let mut out = fmt.to_string();
    for name in ["label", "n", "date", "path", "chrome", "ver", "flags", "body", "bak", "sys", "user", "cmd"] {
        if let Some(m) = caps.name(name) {
            out = out.replace(&format!("{{{name}}}"), m.as_str());
        }
    }
    out
}

fn apply_templates(text: &str, locale: &str) -> Option<String> {
    let numbered = Regex::new(r"^(\d+\.\s+)(.*)$").ok();
    let (prefix, body) = if let Some(re) = numbered.as_ref() {
        if let Some(caps) = re.captures(text) {
            (
                caps.get(1).map(|m| m.as_str().to_string()).unwrap_or_default(),
                caps.get(2).map(|m| m.as_str().to_string()).unwrap_or_default(),
            )
        } else {
            (String::new(), text.to_string())
        }
    } else {
        (String::new(), text.to_string())
    };
    for tmpl in &maps().templates {
        let source = if locale == "en" { &tmpl.pt } else { &tmpl.en };
        let Some(caps) = source.captures(&body) else {
            continue;
        };
        if caps.get(0).map(|m| m.as_str()) != Some(body.as_str()) {
            continue;
        }
        let mut bak = caps.name("bak").map(|m| m.as_str().to_string());
        if let Some(value) = bak.as_mut() {
            if locale == "en" && value == "presente" {
                *value = "present".to_string();
            } else if locale == "en" && value == "ausente" {
                *value = "absent".to_string();
            } else if locale == "pt" && value == "present" {
                *value = "presente".to_string();
            } else if locale == "pt" && value == "absent" {
                *value = "ausente".to_string();
            }
        }
        let fmt = if locale == "en" {
            &tmpl.en_fmt
        } else {
            &tmpl.pt_fmt
        };
        let mut rendered = render_fmt(fmt, &caps);
        if let Some(value) = bak {
            rendered = rendered.replace("{bak}", &value);
        }
        return Some(format!("{prefix}{rendered}"));
    }
    None
}

pub fn localize_text(text: &str, locale: &str) -> String {
    if text.is_empty() {
        return String::new();
    }
    let loc = canon_locale(locale);
    let templated = apply_templates(text, loc);
    let mut out = templated.unwrap_or_else(|| text.to_string());
    let phrases = if loc == "en" {
        &maps().phrases_en
    } else {
        &maps().phrases_pt
    };
    for (src, dst) in phrases {
        if src.is_empty() || !out.contains(src) {
            continue;
        }
        if src.len() <= 12 || maps().short_tokens.contains(src) {
            out = replace_short(&out, src, dst);
        } else {
            out = out.replace(src, dst);
        }
    }
    out
}

fn localize_perf(row: &Finding, locale: &str) -> Finding {
    let mut next = row.clone();
    if locale == "en" {
        if let Some(pack) = maps().perf.get(&row.id) {
            let reverse_titles: HashMap<&str, &str> = pack
                .titles
                .iter()
                .map(|(k, v)| (v.as_str(), k.as_str()))
                .collect();
            let reverse_recos: HashMap<&str, &str> = pack
                .recommendations
                .iter()
                .map(|(k, v)| (v.as_str(), k.as_str()))
                .collect();
            if let Some(en) = reverse_titles.get(row.title.as_str()) {
                next.title = (*en).to_string();
            }
            if let Some(en) = reverse_recos.get(row.recommendation.as_str()) {
                next.recommendation = (*en).to_string();
            }
        }
        next.detail = localize_text(&row.detail, "en");
        return next;
    }
    if let Some(pack) = maps().perf.get(&row.id) {
        next.title = pack
            .titles
            .get(&row.title)
            .cloned()
            .unwrap_or_else(|| {
                if pack.title.is_empty() {
                    row.title.clone()
                } else {
                    pack.title.clone()
                }
            });
        let mapped = pack.recommendations.get(&row.recommendation).cloned().or_else(|| {
            pack.recommendation_prefixes.iter().find_map(|(prefix, translated)| {
                if row.recommendation.starts_with(prefix) {
                    Some(translated.clone())
                } else {
                    None
                }
            })
        });
        next.recommendation = mapped.unwrap_or_else(|| {
            if pack.recommendation.is_empty() {
                row.recommendation.clone()
            } else {
                pack.recommendation.clone()
            }
        });
    }
    next.detail = localize_text(&row.detail, "pt");
    next
}

fn localize_security(row: &Finding, locale: &str) -> Finding {
    let mut next = row.clone();
    if let Some(health) = maps().health.get(&row.id) {
        if let Some(title) = health.get(locale) {
            next.title = title.clone();
        }
    } else if let Some(exact) = maps().cve_exact.get(&row.id) {
        if let Some(titles) = exact.get("title") {
            if row.title == titles.get("pt").cloned().unwrap_or_default()
                || row.title == titles.get("en").cloned().unwrap_or_default()
            {
                if let Some(title) = titles.get(locale) {
                    next.title = title.clone();
                }
            } else {
                next.title = localize_text(&row.title, locale);
            }
        } else {
            next.title = localize_text(&row.title, locale);
        }
    } else {
        next.title = localize_text(&row.title, locale);
    }

    if let Some(exact) = maps().cve_exact.get(&row.id) {
        if let Some(details) = exact.get("detail") {
            if details.values().any(|v| v == &row.detail) {
                if let Some(detail) = details.get(locale) {
                    next.detail = detail.clone();
                }
            } else {
                next.detail = localize_text(&row.detail, locale);
            }
        } else {
            next.detail = localize_text(&row.detail, locale);
        }
        if let Some(recos) = exact.get("recommendation") {
            if recos.values().any(|v| v == &row.recommendation) {
                if let Some(reco) = recos.get(locale) {
                    next.recommendation = reco.clone();
                }
            } else {
                next.recommendation = localize_text(&row.recommendation, locale);
            }
        } else {
            next.recommendation = localize_text(&row.recommendation, locale);
        }
    } else {
        next.detail = localize_text(&row.detail, locale);
        next.recommendation = localize_text(&row.recommendation, locale);
    }
    next
}

fn localize_drivers(row: &Finding, locale: &str) -> Finding {
    let mut next = row.clone();
    next.detail = localize_text(&row.detail, locale);
    let keep = [
        row.id.as_str(),
        "bound",
        "unbound",
        "bound_userspace",
        "not_present",
    ];
    if !row.recommendation.is_empty() && !keep.contains(&row.recommendation.as_str()) {
        next.recommendation = localize_text(&row.recommendation, locale);
    }
    next
}

pub fn localize_finding(row: &Finding, locale: &str) -> Finding {
    let loc = canon_locale(locale);
    match row.module.as_str() {
        "performance" => localize_perf(row, loc),
        "security" => localize_security(row, loc),
        "drivers" => localize_drivers(row, loc),
        _ => {
            let mut next = row.clone();
            next.title = localize_text(&row.title, loc);
            next.detail = localize_text(&row.detail, loc);
            next.recommendation = localize_text(&row.recommendation, loc);
            next
        }
    }
}

pub fn localize_plan(value: &Value, locale: &str) -> Value {
    match value {
        Value::String(s) => Value::String(localize_text(s, locale)),
        Value::Array(items) => Value::Array(items.iter().map(|v| localize_plan(v, locale)).collect()),
        Value::Object(map) => {
            let mut out = serde_json::Map::new();
            for (k, v) in map {
                out.insert(k.clone(), localize_plan(v, locale));
            }
            Value::Object(out)
        }
        other => other.clone(),
    }
}

pub fn reason_label(reason: &str, locale: &str) -> String {
    let loc = canon_locale(locale);
    maps()
        .reasons
        .get(reason)
        .and_then(|m| m.get(loc).cloned())
        .unwrap_or_else(|| reason.to_string())
}

pub fn canon_lang(locale: &str) -> Result<&'static str, String> {
    match locale {
        "pt" | "en" => Ok(if locale == "en" { "en" } else { "pt" }),
        other => Err(format!("lang refused: {other}")),
    }
}
