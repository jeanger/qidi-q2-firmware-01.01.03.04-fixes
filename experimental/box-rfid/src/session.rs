//! Course of a reading (SPEC.md section 4).
//!
//! While the adapter waits for a query, the host may run other code that stops
//! this reading or starts another one. Every reading therefore has an id, and
//! events with an outdated id change nothing.
//!
//! ```text
//! idle --start--> active, no data --usable reading--> active, first reading kept
//!                                                       |
//!   second usable reading: equal -> decode, different -> silent end
//! ```
//!
//! `stop`, a new `start` and the time limit end an active reading at any point,
//! each with a message. Readings without usable data change nothing.
//!
//! All times are reactor times in seconds.

use crate::decode::{Tag, decode};

/// A reading ends when more than this time has passed since its start.
pub const TIME_LIMIT: f64 = 30.0;
/// Time from one poll to the next.
pub const POLL_INTERVAL: f64 = 0.3;

/// What the adapter must do. The default means: finished, nothing to report.
#[derive(Debug, Default, Clone, PartialEq)]
pub struct Actions {
    /// Send one query and report its result with [`Session::reading`].
    pub query: bool,
    /// Text for the user.
    pub message: Option<String>,
    /// Tag to store.
    pub store: Option<Tag>,
    /// Time of the next poll. Without it (and without `query`) there is none.
    pub next_poll: Option<f64>,
}

/// The reading in progress.
#[derive(Debug)]
struct Active {
    id: u64,
    /// Name of the slot for people, such as `1A`.
    label: String,
    /// Name of the slot for programs, such as `slot0`.
    slot: String,
    /// The time limit counts from here.
    started: f64,
    /// Complete data of the first usable reading.
    first: Option<Vec<u8>>,
}

/// State of one reader. `active` is `None` while no reading is in progress.
#[derive(Debug, Default)]
pub struct Session {
    last_id: u64,
    active: Option<Active>,
}

impl Session {
    /// Begins a reading. Returns its id and the message about a reading that
    /// was still active; that message names the earlier slot (D1).
    pub fn start(&mut self, label: String, slot: String, now: f64) -> (u64, Option<String>) {
        let message = self.stop();
        self.last_id = self.last_id.wrapping_add(1);
        self.active = Some(Active {
            id: self.last_id,
            label,
            slot,
            started: now,
            first: None,
        });
        (self.last_id, message)
    }

    /// The ignored first query is done: the time limit counts from `now`.
    /// Returns whether the reading is still active and must be polled.
    pub fn started(&mut self, id: u64, now: f64) -> bool {
        match self.current(id) {
            Some(active) => {
                active.started = now;
                true
            }
            None => false,
        }
    }

    /// The timer has expired. Asks for a query, or ends the reading when the time
    /// limit is exceeded. Exactly 30.0 s are still within the limit.
    pub fn poll(&mut self, id: u64, now: f64) -> Actions {
        let Some(active) = self.current(id) else {
            return Actions::default();
        };
        if now - active.started > TIME_LIMIT {
            return Actions {
                message: self.stop(),
                ..Actions::default()
            };
        }
        Actions {
            query: true,
            ..Actions::default()
        }
    }

    /// Result of a query; `data` is `None` without usable data. `polled` is the
    /// time given to [`Session::poll`]: the interval does not depend on how long
    /// the query took.
    pub fn reading(&mut self, id: u64, polled: f64, data: Option<&[u8]>) -> Actions {
        let Some(active) = self.current(id) else {
            return Actions::default();
        };
        match (data, &active.first) {
            (Some(second), Some(first)) => {
                // Compare everything, including bytes the decoder ignores.
                let equal = first == second;
                // Either way the reading is over.
                match self.active.take() {
                    Some(active) if equal => evaluate(&active, second),
                    _ => Actions::default(),
                }
            }
            (data, _) => {
                if let Some(data) = data {
                    active.first = Some(data.to_vec());
                }
                Actions {
                    next_poll: Some(polled + POLL_INTERVAL),
                    ..Actions::default()
                }
            }
        }
    }

    /// Ends the active reading, if any, and returns the message for it.
    pub fn stop(&mut self) -> Option<String> {
        let active = self.active.take()?;
        Some(format!("{} did not recognize the filament", active.label))
    }

    /// Ends the active reading without a message, after an internal error. Ids
    /// keep counting, so late events of earlier readings stay outdated.
    pub fn abort(&mut self) {
        self.active = None;
    }

    /// The active reading, unless `id` belongs to an earlier one.
    fn current(&mut self, id: u64) -> Option<&mut Active> {
        self.active.as_mut().filter(|active| active.id == id)
    }
}

/// Result of two equal readings: what to report and what to store.
fn evaluate(active: &Active, data: &[u8]) -> Actions {
    let store = decode(data);
    let message = match &store {
        None => Some(format!("Unrecognized label read in {}", active.label)),
        // Old tags are stored without a message.
        Some(Tag::Old { .. }) => None,
        Some(Tag::New {
            material,
            version,
            colors,
        }) => {
            // SPEC.md section 5 fixes the format of this line: the colours
            // appear as a Python list.
            // Only hexadecimal digits, so quoting needs no escapes.
            let colors: Vec<_> = colors.iter().map(|c| format!("'{c}'")).collect();
            Some(format!(
                "rfid_respond:filament_id={material} version={version} color_array=[{}] slot={}",
                colors.join(", "),
                active.slot
            ))
        }
    };
    Actions {
        message,
        store,
        ..Actions::default()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const TAG: [u8; 16] = [b'A', 5, 0x12, 255, 128, 0, 1, 2, 3, 0, 0, 0, 0, 0, 0, 0];
    const OLD: [u8; 16] = [1, 9, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0];

    fn begin(session: &mut Session, label: &str, slot: &str) -> (u64, Option<String>) {
        session.start(label.into(), slot.into(), 0.0)
    }

    fn read_twice(first: &[u8], second: &[u8]) -> Actions {
        let mut s = Session::default();
        let (id, _) = begin(&mut s, "1A", "slot0");
        assert_eq!(s.reading(id, 1.0, Some(first)).next_poll, Some(1.3));
        let result = s.reading(id, 2.0, Some(second));
        assert_eq!(s.stop(), None, "a decided reading is no longer active");
        result
    }

    #[test]
    fn time_limit_both_sides() {
        let mut s = Session::default();
        let (id, _) = begin(&mut s, "1A", "slot0");
        assert!(s.started(id, 100.0));
        assert!(s.poll(id, 129.9).query);
        assert!(s.poll(id, 130.0).query);
        let late = s.poll(id, 130.0_f64.next_up());
        assert!(!late.query);
        assert_eq!(late.next_poll, None);
        assert_eq!(late.message.unwrap(), "1A did not recognize the filament");
        assert_eq!(s.poll(id, 131.0), Actions::default());
    }

    #[test]
    fn equal_new_tags_are_stored() {
        let result = read_twice(&TAG, &TAG);
        assert_eq!(result.store, decode(&TAG));
        assert_eq!(result.next_poll, None);
        assert_eq!(
            result.message.unwrap(),
            "rfid_respond:filament_id=QFA05 version=1 \
             color_array=['FF8000', '010203'] slot=slot0"
        );
    }

    #[test]
    fn no_colors_give_an_empty_list() {
        let mut tag = TAG;
        tag[2] = 0x10;
        let message = read_twice(&tag, &tag).message.unwrap();
        assert!(message.contains(" color_array=[] "), "{message}");
    }

    #[test]
    fn old_tags_are_stored_without_message() {
        let result = read_twice(&OLD, &OLD);
        assert_eq!((result.message, result.store), (None, decode(&OLD)));
    }

    #[test]
    fn unrecognized_tags_are_reported_only() {
        let result = read_twice(&[], &[]);
        assert_eq!(result.store, None);
        assert_eq!(result.message.unwrap(), "Unrecognized label read in 1A");
    }

    #[test]
    fn different_readings_finish_silently() {
        let mut long = TAG.to_vec();
        long.push(0);
        assert_eq!(read_twice(&TAG, &OLD), Actions::default());
        assert_eq!(read_twice(&TAG, &long), Actions::default());
    }

    #[test]
    fn unusable_reading_keeps_the_first_one() {
        let mut s = Session::default();
        let (id, _) = begin(&mut s, "1A", "slot0");
        s.reading(id, 0.0, Some(&TAG));
        assert_eq!(s.reading(id, 1.0, None).next_poll, Some(1.3));
        assert!(s.reading(id, 2.0, Some(&TAG)).store.is_some());
    }

    #[test]
    fn second_start_names_the_first_slot_and_outdates_its_events() {
        let mut s = Session::default();
        let (first, none) = begin(&mut s, "1A", "slot0");
        assert_eq!(none, None);
        s.reading(first, 0.0, Some(&TAG));
        let (second, message) = begin(&mut s, "1B", "slot1");
        assert_eq!(message.unwrap(), "1A did not recognize the filament");
        assert!(!s.started(first, 1.0));
        assert_eq!(s.poll(first, 99.0), Actions::default());
        assert_eq!(s.reading(first, 1.0, Some(&TAG)), Actions::default());
        // The new reading has no first value yet and is still active.
        assert!(s.reading(second, 1.0, Some(&TAG)).next_poll.is_some());
        assert_eq!(s.stop().unwrap(), "1B did not recognize the filament");
    }
}
