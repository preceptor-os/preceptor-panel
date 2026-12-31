use std::io::Read;
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, Instant};

#[derive(Debug, Clone)]
pub struct RunResult {
    pub argv: Vec<String>,
    pub returncode: i32,
    pub stdout: String,
    pub stderr: String,
    pub timed_out: bool,
    pub os_error: Option<String>,
}

impl RunResult {
    pub fn transport_failed(&self) -> bool {
        self.timed_out || self.os_error.is_some()
    }
}

fn read_pipe(mut pipe: impl Read) -> String {
    let mut buf = Vec::new();
    let _ = pipe.read_to_end(&mut buf);
    String::from_utf8_lossy(&buf).into_owned()
}

pub fn run_argv(argv: &[String], timeout_s: u64) -> RunResult {
    if argv.is_empty() || argv.iter().any(|part| part.is_empty()) {
        return RunResult {
            argv: argv.to_vec(),
            returncode: 2,
            stdout: String::new(),
            stderr: String::new(),
            timed_out: false,
            os_error: Some("argv must be a non-empty list of strings".to_string()),
        };
    }
    let mut cmd = Command::new(&argv[0]);
    cmd.args(&argv[1..])
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());
    let mut child = match cmd.spawn() {
        Ok(child) => child,
        Err(err) => {
            return RunResult {
                argv: argv.to_vec(),
                returncode: 127,
                stdout: String::new(),
                stderr: String::new(),
                timed_out: false,
                os_error: Some(err.to_string()),
            };
        }
    };
    let stdout_pipe = child.stdout.take();
    let stderr_pipe = child.stderr.take();
    let stdout_handle = thread::spawn(move || stdout_pipe.map(read_pipe).unwrap_or_default());
    let stderr_handle = thread::spawn(move || stderr_pipe.map(read_pipe).unwrap_or_default());

    let deadline = Instant::now() + Duration::from_secs(timeout_s);
    loop {
        match child.try_wait() {
            Ok(Some(status)) => {
                let stdout = stdout_handle.join().unwrap_or_default();
                let stderr = stderr_handle.join().unwrap_or_default();
                return RunResult {
                    argv: argv.to_vec(),
                    returncode: status.code().unwrap_or(1),
                    stdout,
                    stderr,
                    timed_out: false,
                    os_error: None,
                };
            }
            Ok(None) => {
                if Instant::now() >= deadline {
                    let _ = child.kill();
                    let _ = child.wait();
                    break;
                }
                thread::sleep(Duration::from_millis(40));
            }
            Err(err) => {
                let _ = child.kill();
                let stdout = stdout_handle.join().unwrap_or_default();
                let stderr = stderr_handle.join().unwrap_or_default();
                return RunResult {
                    argv: argv.to_vec(),
                    returncode: 1,
                    stdout,
                    stderr,
                    timed_out: false,
                    os_error: Some(err.to_string()),
                };
            }
        }
    }
    let stdout = stdout_handle.join().unwrap_or_default();
    let stderr = stderr_handle.join().unwrap_or_default();
    RunResult {
        argv: argv.to_vec(),
        returncode: 124,
        stdout,
        stderr,
        timed_out: true,
        os_error: None,
    }
}
