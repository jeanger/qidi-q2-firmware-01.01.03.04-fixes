#![forbid(unsafe_code)]
use std::collections::BTreeMap;
use std::env;
use std::fs::{self, File, Metadata};
use std::io::{self, Read, Write};
use std::os::unix::fs::MetadataExt;
use std::path::{Path, PathBuf};
use std::thread;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

const MAX_STATUS: u64 = 32 * 1024;
const MAX_PIDS: usize = 1024;
const USAGE: &str = "q2-observe memory [--samples N] [--interval SECONDS]\nq2-observe variables PATH [--samples N] [--interval SECONDS]\nN=0 watches until stopped; default 1. Interval 2–60 seconds; default 2.";

#[derive(Debug, PartialEq, Eq)]
struct Memory {
    total: u64,
    available: u64,
    swap_total: Option<u64>,
    swap_free: Option<u64>,
    unreclaim: Option<u64>,
}

fn kib_field(text: &str, name: &str) -> Option<u64> {
    text.lines().find_map(|line| {
        let (key, value) = line.split_once(':')?;
        if key != name {
            return None;
        }
        let mut words = value.split_whitespace();
        let n = words.next()?.parse().ok()?;
        (words.next() == Some("kB") && words.next().is_none()).then_some(n)
    })
}

fn parse_memory(text: &str) -> io::Result<Memory> {
    let bad = || io::Error::new(io::ErrorKind::InvalidData, "invalid MemTotal/MemAvailable");
    let total = kib_field(text, "MemTotal")
        .filter(|n| *n > 0)
        .ok_or_else(bad)?;
    let available = kib_field(text, "MemAvailable")
        .filter(|n| *n <= total)
        .ok_or_else(bad)?;
    Ok(Memory {
        total,
        available,
        swap_total: kib_field(text, "SwapTotal"),
        swap_free: kib_field(text, "SwapFree"),
        unreclaim: kib_field(text, "SUnreclaim"),
    })
}

fn read_limited(path: &Path) -> io::Result<String> {
    let mut bytes = Vec::new();
    File::open(path)?
        .take(MAX_STATUS + 1)
        .read_to_end(&mut bytes)?;
    if bytes.len() as u64 > MAX_STATUS {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "oversize proc record",
        ));
    }
    Ok(String::from_utf8_lossy(&bytes).into_owned())
}

#[derive(Default)]
struct Pressure {
    previous: Option<u64>,
    minimum: Option<u64>,
    recovery_samples: u8,
}

#[derive(Debug, PartialEq, Eq)]
enum Event {
    Start,
    Deepen,
    End,
    None,
}

impl Pressure {
    fn sample(&mut self, m: &Memory) -> Event {
        // Relative thresholds scale with actual usable RAM. Diagnostic heuristics, not safety limits.
        let low = m.total / 5;
        let recovered = m.total / 4;
        let rapid_drop = self.previous.is_some_and(|p| {
            p.saturating_sub(m.available) >= m.total / 8 && m.available < m.total / 3
        });
        self.previous = Some(m.available);
        if let Some(minimum) = self.minimum {
            if m.available >= recovered {
                self.recovery_samples += 1;
                if self.recovery_samples >= 3 {
                    self.minimum = None;
                    self.recovery_samples = 0;
                    return Event::End;
                }
            } else {
                self.recovery_samples = 0;
            }
            if minimum.saturating_sub(m.available) >= m.total / 10 {
                self.minimum = Some(m.available);
                return Event::Deepen;
            }
        } else if m.available <= low || rapid_drop {
            self.minimum = Some(m.available);
            return Event::Start;
        }
        Event::None
    }
}

#[derive(Default)]
struct Group {
    processes: usize,
    rss: u64,
    swap: u64,
}

struct ProcessSnapshot {
    rows: Vec<(String, Group)>,
    missing: usize,
    limited: bool,
}

fn groups(proc_root: &Path) -> io::Result<ProcessSnapshot> {
    let mut groups = BTreeMap::<String, Group>::new();
    let mut seen = 0;
    let mut missing = 0;
    let mut limited = false;
    for entry in fs::read_dir(proc_root)? {
        let entry = match entry {
            Ok(entry) => entry,
            Err(_) => {
                missing += 1;
                continue;
            }
        };
        let name = entry.file_name();
        if !name
            .to_str()
            .is_some_and(|s| !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit()))
        {
            continue;
        }
        if seen == MAX_PIDS {
            limited = true;
            break;
        }
        seen += 1;
        let Ok(status) = read_limited(&entry.path().join("status")) else {
            missing += 1;
            continue;
        };
        let Some(rss) = kib_field(&status, "VmRSS") else {
            // Kernel threads have no RSS. This also covers incomplete records.
            missing += 1;
            continue;
        };
        let name: String = status
            .lines()
            .find_map(|s| s.strip_prefix("Name:"))
            .unwrap_or("unknown")
            .trim()
            .chars()
            .take(64)
            .map(|c| if c.is_control() { '?' } else { c })
            .collect();
        let group = groups.entry(name).or_default();
        group.processes += 1;
        group.rss = group.rss.saturating_add(rss);
        group.swap = group
            .swap
            .saturating_add(kib_field(&status, "VmSwap").unwrap_or(0));
    }
    let mut rows: Vec<_> = groups.into_iter().collect();
    rows.sort_by(|a, b| {
        b.1.rss
            .saturating_add(b.1.swap)
            .cmp(&a.1.rss.saturating_add(a.1.swap))
            .then_with(|| a.0.cmp(&b.0))
    });
    rows.truncate(8);
    Ok(ProcessSnapshot {
        rows,
        missing,
        limited,
    })
}

fn now() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs()
}

fn run_memory(samples: u64, interval: Duration, out: &mut impl Write) -> io::Result<()> {
    let mut pressure = Pressure::default();
    let mut index = 0u64;
    let root = Path::new("/proc");
    loop {
        let m = parse_memory(&read_limited(&root.join("meminfo"))?)?;
        let event = pressure.sample(&m);
        writeln!(out, "{} memory total_kib={} available_kib={} swap_total_kib={:?} swap_free_kib={:?} sunreclaim_kib={:?} event={:?}",
            now(), m.total, m.available, m.swap_total, m.swap_free, m.unreclaim, event)?;
        if samples == 1 || matches!(event, Event::Start | Event::Deepen) {
            match groups(root) {
                Ok(ProcessSnapshot {
                    rows,
                    missing,
                    limited,
                }) => {
                    writeln!(
                        out,
                        "{} process_snapshot skipped={} limit_reached={}",
                        now(),
                        missing,
                        limited
                    )?;
                    for (name, group) in rows {
                        writeln!(
                            out,
                            "  name={:?} count={} rss_kib={} swap_kib={}",
                            name, group.processes, group.rss, group.swap
                        )?;
                    }
                }
                Err(err) => writeln!(out, "{} process_snapshot_error={}", now(), err)?,
            }
        }
        out.flush()?;
        index = index.saturating_add(1);
        if samples != 0 && index >= samples {
            return Ok(());
        }
        thread::sleep(interval);
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct Stamp {
    dev: u64,
    inode: u64,
    size: u64,
    mtime: (i64, i64),
    ctime: (i64, i64),
}

impl Stamp {
    fn from(m: &Metadata) -> Self {
        Self {
            dev: m.dev(),
            inode: m.ino(),
            size: m.len(),
            mtime: (m.mtime(), m.mtime_nsec()),
            ctime: (m.ctime(), m.ctime_nsec()),
        }
    }
}

#[derive(Debug, PartialEq, Eq)]
enum Observation {
    Missing,
    Unreadable(io::ErrorKind),
    NotRegular,
    File(Stamp),
}

fn observe(path: &Path) -> Observation {
    match fs::symlink_metadata(path) {
        Ok(m) if m.is_file() => Observation::File(Stamp::from(&m)),
        Ok(_) => Observation::NotRegular,
        Err(e) if e.kind() == io::ErrorKind::NotFound => Observation::Missing,
        Err(e) => Observation::Unreadable(e.kind()),
    }
}

fn change(old: &Observation, new: &Observation) -> &'static str {
    match (old, new) {
        (a, b) if a == b => "unchanged",
        (Observation::File(a), Observation::File(b)) if (a.dev, a.inode) != (b.dev, b.inode) => {
            "identity_changed"
        }
        (Observation::File(a), Observation::File(b)) if b.size < a.size => "same_identity_shrank",
        (Observation::File(_), Observation::File(_)) => "same_identity_metadata_changed",
        (_, Observation::Missing) => "missing",
        (_, Observation::File(_)) => "file_present",
        _ => "unavailable",
    }
}

fn run_variables(
    path: &Path,
    samples: u64,
    interval: Duration,
    out: &mut impl Write,
) -> io::Result<()> {
    let mut previous = None;
    let mut index = 0u64;
    loop {
        let current = observe(path);
        let event = previous
            .as_ref()
            .map_or("initial", |old| change(old, &current));
        if event != "unchanged" {
            writeln!(out, "{} variables event={} {:?}", now(), event, current)?;
            out.flush()?;
        }
        previous = Some(current);
        index = index.saturating_add(1);
        if samples != 0 && index >= samples {
            return Ok(());
        }
        thread::sleep(interval);
    }
}

fn options(mut args: impl Iterator<Item = String>) -> Result<(u64, Duration), String> {
    let mut samples = 1u64;
    let mut seconds = 2u64;
    while let Some(flag) = args.next() {
        let n: u64 = args
            .next()
            .ok_or_else(|| format!("missing value for {flag}"))?
            .parse()
            .map_err(|_| format!("invalid number for {flag}"))?;
        match flag.as_str() {
            "--samples" => samples = n,
            "--interval" if (2..=60).contains(&n) => seconds = n,
            _ => return Err(format!("invalid option: {flag}")),
        }
    }
    Ok((samples, Duration::from_secs(seconds)))
}

fn run() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = env::args().skip(1);
    let command = args.next().ok_or(USAGE)?;
    if command == "--help" || command == "-h" {
        println!("{USAGE}");
        return Ok(());
    }
    let path = if command == "variables" {
        Some(PathBuf::from(
            args.next()
                .filter(|s| !s.starts_with('-'))
                .ok_or("variables requires an explicit path")?,
        ))
    } else {
        None
    };
    let (samples, interval) = options(args)?;
    let mut out = io::stdout().lock();
    match command.as_str() {
        "memory" => run_memory(samples, interval, &mut out)?,
        "variables" => run_variables(&path.ok_or("missing path")?, samples, interval, &mut out)?,
        _ => return Err(USAGE.into()),
    }
    Ok(())
}

fn main() {
    if let Err(err) = run() {
        if err
            .downcast_ref::<io::Error>()
            .is_some_and(|e| e.kind() == io::ErrorKind::BrokenPipe)
        {
            return;
        }
        eprintln!("q2-observe: {err}");
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn mem(available: u64) -> Memory {
        Memory {
            total: 500_000,
            available,
            swap_total: None,
            swap_free: None,
            unreclaim: None,
        }
    }

    #[test]
    fn memory_parser_requires_available_and_kib_units() {
        assert_eq!(
            parse_memory("MemTotal: 500000 kB\nMemAvailable: 295000 kB\n").unwrap(),
            mem(295_000)
        );
        assert!(parse_memory("MemTotal: 500000 kB\nMemFree: 20000 kB\n").is_err());
        assert!(parse_memory("MemTotal: 500000 kB\nMemAvailable: 9 MB\n").is_err());
        assert!(parse_memory("MemTotal: 10 kB\nMemAvailable: 11 kB\n").is_err());
    }

    #[test]
    fn pressure_start_deepen_and_recovery() {
        let mut p = Pressure::default();
        for (available, event) in [
            (250_000, Event::None),
            (95_000, Event::Start),
            (80_000, Event::None),
            (40_000, Event::Deepen),
            (140_000, Event::None),
            (120_000, Event::None),
            (140_000, Event::None),
            (140_000, Event::None),
            (140_000, Event::End),
        ] {
            assert_eq!(p.sample(&mem(available)), event);
        }
    }

    #[test]
    fn rapid_fall_triggers_before_low_threshold() {
        let mut p = Pressure::default();
        assert_eq!(p.sample(&mem(245_000)), Event::None);
        assert_eq!(p.sample(&mem(150_000)), Event::Start);
    }

    #[test]
    fn variable_metadata_changes_are_not_semantic_assertions() {
        let a = Stamp {
            dev: 1,
            inode: 3,
            size: 60,
            mtime: (1, 0),
            ctime: (1, 0),
        };
        let old = Observation::File(a.clone());
        assert_eq!(change(&old, &Observation::File(a.clone())), "unchanged");
        assert_eq!(
            change(
                &old,
                &Observation::File(Stamp {
                    size: 0,
                    ..a.clone()
                })
            ),
            "same_identity_shrank"
        );
        assert_eq!(
            change(
                &old,
                &Observation::File(Stamp {
                    inode: 4,
                    ..a.clone()
                })
            ),
            "identity_changed"
        );
        assert_eq!(
            change(&old, &Observation::File(Stamp { mtime: (2, 0), ..a })),
            "same_identity_metadata_changed"
        );
        assert_eq!(change(&old, &Observation::Missing), "missing");
        assert_eq!(change(&Observation::Missing, &old), "file_present");
    }

    #[test]
    fn actual_file_metadata_and_symlink_are_observed_without_reading_values() {
        let dir = env::temp_dir().join(format!(
            "q2-observe-test-{}-{}",
            std::process::id(),
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        fs::create_dir(&dir).unwrap();
        let file = dir.join("variables");
        let replacement = dir.join("replacement");
        assert_eq!(observe(&file), Observation::Missing);
        fs::write(&file, "example = 123456\n").unwrap();
        let before = observe(&file);
        fs::write(&file, "x").unwrap();
        assert_eq!(change(&before, &observe(&file)), "same_identity_shrank");
        let before = observe(&file);
        fs::write(&replacement, "replacement").unwrap();
        fs::rename(&replacement, &file).unwrap();
        assert_eq!(change(&before, &observe(&file)), "identity_changed");
        std::os::unix::fs::symlink(&file, &replacement).unwrap();
        assert_eq!(observe(&replacement), Observation::NotRegular);
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn process_groups_rank_and_count_missing_records() {
        let dir = env::temp_dir().join(format!(
            "q2-observe-proc-{}-{}",
            std::process::id(),
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        fs::create_dir(&dir).unwrap();
        for (pid, name, rss, swap) in [
            (1, "worker", 10, 4),
            (2, "worker", 20, 1),
            (3, "other", 12, 0),
        ] {
            let process = dir.join(pid.to_string());
            fs::create_dir(&process).unwrap();
            fs::write(
                process.join("status"),
                format!("Name: {name}\nVmRSS: {rss} kB\nVmSwap: {swap} kB\n"),
            )
            .unwrap();
        }
        fs::create_dir(dir.join("4")).unwrap();
        let snapshot = groups(&dir).unwrap();
        assert_eq!(snapshot.missing, 1);
        assert!(!snapshot.limited);
        assert_eq!(snapshot.rows.len(), 2);
        assert_eq!(snapshot.rows[0].0, "worker");
        assert_eq!(snapshot.rows[0].1.processes, 2);
        assert_eq!(snapshot.rows[0].1.rss, 30);
        assert_eq!(snapshot.rows[0].1.swap, 5);
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn options_reject_overly_frequent_polling() {
        assert!(options(["--interval", "1"].map(String::from).into_iter()).is_err());
        assert_eq!(
            options(
                ["--samples", "0", "--interval", "5"]
                    .map(String::from)
                    .into_iter()
            )
            .unwrap(),
            (0, Duration::from_secs(5))
        );
    }
}
