use std::process::ExitCode;

use clap::{Parser, Subcommand};
use preceptor_panel_core::apply::{apply_updates, preview_apply};
use preceptor_panel_core::module_apply::{apply_module, preview_module, revert_performance};
use preceptor_panel_core::i18n::canon_lang;
use preceptor_panel_core::persist::{hide_finding, load_hidden, unhide_finding};
use preceptor_panel_core::prefs::{load_prefs, set_pref};
use preceptor_panel_core::scan::run_scan_mode;
use preceptor_panel_core::snapshot::snapshot_from_disk;

#[derive(Parser, Debug)]
#[command(name = "preceptor-panel-core", about = "Native JSON core for Preceptor Panel")]
struct Cli {
    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand, Debug)]
enum Commands {
    Scan {
        #[arg(long)]
        json: bool,
        #[arg(long)]
        lang: String,
        #[arg(long)]
        offline: bool,
    },
    Snapshot {
        #[arg(long)]
        json: bool,
        #[arg(long)]
        lang: String,
    },
    Hide {
        #[arg(long)]
        module: String,
        #[arg(long)]
        id: String,
        #[arg(long, default_value = "vendor_wait")]
        reason: String,
    },
    Unhide {
        #[arg(long)]
        module: String,
        #[arg(long)]
        id: String,
    },
    HideList {
        #[arg(long)]
        json: bool,
    },
    Export {
        #[arg(long)]
        json: bool,
        #[arg(long)]
        lang: String,
    },
    Preview {
        #[arg(long)]
        json: bool,
        #[arg(long)]
        provider: String,
    },
    Apply {
        #[arg(long)]
        json: bool,
        #[arg(long)]
        provider: String,
        #[arg(long)]
        confirm: bool,
        #[arg(long, default_value = "")]
        plan_id: String,
    },
    PreviewModule {
        #[arg(long)]
        json: bool,
        #[arg(long)]
        module: String,
        #[arg(long)]
        lang: String,
    },
    ApplyModule {
        #[arg(long)]
        json: bool,
        #[arg(long)]
        module: String,
        #[arg(long)]
        confirm: bool,
        #[arg(long)]
        lang: String,
    },
    RevertModule {
        #[arg(long)]
        json: bool,
        #[arg(long)]
        module: String,
        #[arg(long)]
        confirm: bool,
    },
    Prefs {
        #[arg(long)]
        json: bool,
    },
    PrefsSet {
        #[arg(long)]
        json: bool,
        #[arg(long)]
        key: String,
        #[arg(long)]
        value: String,
    },
}

fn print_json<T: serde::Serialize>(value: &T) -> Result<(), String> {
    let text = serde_json::to_string_pretty(value).map_err(|e| e.to_string())?;
    println!("{text}");
    Ok(())
}

fn require_json(json: bool) -> Result<(), String> {
    if json {
        Ok(())
    } else {
        Err("this command requires --json".to_string())
    }
}

fn run() -> Result<(), String> {
    let cli = Cli::parse();
    match cli.command {
        Commands::Scan { json, lang, offline } => {
            require_json(json)?;
            let locale = canon_lang(&lang)?;
            let snap = run_scan_mode(locale, offline).map_err(|e| e.to_string())?;
            print_json(&snap)
        }
        Commands::Snapshot { json, lang } => {
            require_json(json)?;
            let locale = canon_lang(&lang)?;
            let snap = snapshot_from_disk(locale).map_err(|e| e.to_string())?;
            print_json(&snap)
        }
        Commands::Hide { module, id, reason } => {
            let file = hide_finding(&module, &id, &reason).map_err(|e| e.to_string())?;
            print_json(&file)
        }
        Commands::Unhide { module, id } => {
            let file = unhide_finding(&module, &id).map_err(|e| e.to_string())?;
            print_json(&file)
        }
        Commands::HideList { json } => {
            require_json(json)?;
            let file = load_hidden().map_err(|e| e.to_string())?;
            print_json(&file)
        }
        Commands::Export { json, lang } => {
            require_json(json)?;
            let locale = canon_lang(&lang)?;
            let snap = snapshot_from_disk(locale).map_err(|e| e.to_string())?;
            print_json(&snap)
        }
        Commands::Preview { json, provider } => {
            require_json(json)?;
            let preview = preview_apply(&provider).map_err(|e| e.to_string())?;
            print_json(&preview)
        }
        Commands::Apply {
            json,
            provider,
            confirm,
            plan_id,
        } => {
            require_json(json)?;
            let result = apply_updates(&provider, confirm, &plan_id).map_err(|e| e.to_string())?;
            print_json(&result)?;
            if result.ok {
                Ok(())
            } else {
                Err(result.status)
            }
        }
        Commands::PreviewModule { json, module, lang } => {
            require_json(json)?;
            let locale = canon_lang(&lang)?;
            let preview = preview_module(&module, locale).map_err(|e| e.to_string())?;
            print_json(&preview)
        }
        Commands::ApplyModule {
            json,
            module,
            confirm,
            lang,
        } => {
            require_json(json)?;
            let locale = canon_lang(&lang)?;
            let result = apply_module(&module, confirm, locale).map_err(|e| e.to_string())?;
            print_json(&result)?;
            if result.ok {
                Ok(())
            } else {
                Err(result.status)
            }
        }
        Commands::RevertModule {
            json,
            module,
            confirm,
        } => {
            require_json(json)?;
            if module != "performance" {
                return Err("revert is only available for performance".to_string());
            }
            let result = revert_performance(confirm).map_err(|e| e.to_string())?;
            print_json(&result)?;
            if result.ok {
                Ok(())
            } else {
                Err(result.status)
            }
        }
        Commands::Prefs { json } => {
            require_json(json)?;
            let prefs = load_prefs().map_err(|e| e.to_string())?;
            print_json(&prefs)
        }
        Commands::PrefsSet { json, key, value } => {
            require_json(json)?;
            let prefs = set_pref(&key, &value).map_err(|e| e.to_string())?;
            print_json(&prefs)
        }
    }
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(err) => {
            eprintln!("{err}");
            ExitCode::from(1)
        }
    }
}
