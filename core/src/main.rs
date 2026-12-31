use std::process::ExitCode;

use clap::{Parser, Subcommand};
use preceptor_panel_core::i18n::canon_lang;
use preceptor_panel_core::persist::{hide_finding, load_hidden, unhide_finding};
use preceptor_panel_core::scan::run_scan;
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
        Commands::Scan { json, lang } => {
            require_json(json)?;
            let locale = canon_lang(&lang)?;
            let snap = run_scan(locale).map_err(|e| e.to_string())?;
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
