pub mod adapters;
pub mod error;
pub mod i18n;
pub mod jsonutil;
pub mod model;
pub mod normalize;
pub mod persist;
pub mod resolve;
pub mod runner;
pub mod scan;
pub mod snapshot;

pub use adapters::{adapt_cve, adapt_drivers, adapt_perf};
pub use error::{CoreError, Result};
pub use i18n::{localize_finding, localize_text};
pub use model::{Finding, HiddenFile, ModuleScan, Snapshot};
pub use persist::{hide_finding, load_hidden, unhide_finding};
pub use scan::run_scan;
pub use snapshot::{build_snapshot, snapshot_from_disk};
