#![forbid(unsafe_code)]
use q2_state::Analyzer;
use serde_json::Value;
use std::env;
use std::fs::File;
use std::io::{self, BufRead, BufReader, Read, Write};
use std::process::ExitCode;

const MAX_LINE: u64 = 256 * 1024;
const HELP: &str = "q2-state --v1-single-box [JSONL_FILE]\nAnalyze full Moonraker status snapshots or monitor_box.py JSONL from the reference Q2/V1 configuration. Stdin if no file. No network or printer writes.";

fn analyze(mut input: impl BufRead, mut out: impl Write) -> io::Result<bool> {
    let mut buffer = Vec::new();
    let mut analyzer = Analyzer::default();
    let mut malformed = false;
    let mut line = 0u64;
    loop {
        buffer.clear();
        let n = (&mut input)
            .take(MAX_LINE + 1)
            .read_until(b'\n', &mut buffer)?;
        if n == 0 {
            break;
        }
        line = line.saturating_add(1);
        if n as u64 > MAX_LINE {
            let mut r = analyzer.gap("oversize_record");
            r["line"] = line.into();
            writeln!(out, "{r}")?;
            return Ok(false); // Do not process the tail as a separate sample.
        }
        if buffer.iter().all(u8::is_ascii_whitespace) {
            continue;
        }
        let mut report = match serde_json::from_slice::<Value>(&buffer) {
            Ok(value) => analyzer.sample(&value),
            Err(_) => {
                malformed = true;
                analyzer.gap("malformed_json")
            }
        };
        report["line"] = line.into();
        writeln!(out, "{report}")?;
        out.flush()?;
    }
    Ok(!malformed)
}

fn run() -> Result<bool, Box<dyn std::error::Error>> {
    let mut args = env::args_os().skip(1);
    let flag = args.next().ok_or(HELP)?;
    if flag == "--help" || flag == "-h" {
        println!("{HELP}");
        return Ok(true);
    }
    if flag != "--v1-single-box" {
        return Err(HELP.into());
    }
    let file = args.next();
    if args.next().is_some() {
        return Err(HELP.into());
    }
    let stdout = io::stdout();
    match file {
        Some(path) => Ok(analyze(BufReader::new(File::open(path)?), stdout.lock())?),
        None => Ok(analyze(io::stdin().lock(), stdout.lock())?),
    }
}
fn main() -> ExitCode {
    match run() {
        Ok(true) => ExitCode::SUCCESS,
        Ok(false) => ExitCode::from(2),
        Err(e)
            if e.downcast_ref::<io::Error>()
                .is_some_and(|x| x.kind() == io::ErrorKind::BrokenPipe) =>
        {
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("q2-state: {e}");
            ExitCode::FAILURE
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn malformed_records_are_reported_without_echoing_input() {
        let mut output = Vec::new();
        assert!(!analyze(&b"not-json-private\n{}\n"[..], &mut output).unwrap());
        let output = String::from_utf8(output).unwrap();
        assert!(output.contains("malformed_json"));
        assert!(output.contains("missing_full_status"));
        assert!(!output.contains("not-json-private"));
    }
    #[test]
    fn oversize_input_is_rejected_without_processing_tail() {
        let mut input = vec![b'x'; MAX_LINE as usize + 1];
        input.extend_from_slice(b"\n{}\n");
        let mut out = Vec::new();
        assert!(!analyze(&input[..], &mut out).unwrap());
        assert_eq!(String::from_utf8(out).unwrap().lines().count(), 1);
    }
}
