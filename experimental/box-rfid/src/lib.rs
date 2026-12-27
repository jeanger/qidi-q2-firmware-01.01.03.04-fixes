//! Core of the RFID reader module: tag decoding and the course of one reading.
//! No I/O and no calls into Python; `python` only converts arguments and results.
//!
//! - [`decode`]: bytes of a tag to material and colours
//! - [`session`]: state machine of a reading, from start to result
//! - `python`: binding for `box_rfid.py`, only with the feature `python`
//!
//! The adapter reports events (start, poll, reading, stop) together with their
//! time and carries out the returned [`session::Actions`]. The core never reads
//! a clock, so every course can be tested without waiting.

pub mod decode;
pub mod session;

#[cfg(feature = "python")]
mod python;
