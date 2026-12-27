//! PyO3 binding. It only converts values.
//!
//! PyO3 turns a panic into `PanicException`, which derives from
//! `BaseException` and could end the host. `guard` therefore catches panics
//! first, ends the reading and raises `CoreError`, an ordinary exception that
//! the adapter can tell from communication errors.

use std::any::Any;
use std::panic::{AssertUnwindSafe, catch_unwind};

use pyo3::create_exception;
use pyo3::exceptions::PyException;
use pyo3::prelude::*;

use crate::decode::Tag;
use crate::session::{Actions, Session};

// Python: `class CoreError(Exception)`, an internal error of this core.
create_exception!(box_rfid_core, CoreError, PyException);

/// Python view of [`Actions`]. All attributes are read-only.
#[pyclass(frozen, name = "Actions")]
struct PyActions(Actions);

#[pymethods]
impl PyActions {
    /// Send a query and pass its result to `Session.reading`.
    #[getter]
    fn query(&self) -> bool {
        self.0.query
    }

    /// Text for the user, or `None`.
    #[getter]
    fn message(&self) -> Option<&str> {
        self.0.message.as_deref()
    }

    /// Time of the next poll, or `None` when the reading is over.
    #[getter]
    fn next_poll(&self) -> Option<f64> {
        self.0.next_poll
    }

    /// `(material, colors)` of a new-format tag to store, otherwise `None`.
    #[getter]
    fn new_tag(&self) -> Option<(String, Vec<String>)> {
        match &self.0.store {
            Some(Tag::New {
                material, colors, ..
            }) => Some((material.clone(), colors.clone())),
            _ => None,
        }
    }

    /// `(material code, color code)` of an old-format tag to store, otherwise
    /// `None`. The adapter translates the codes.
    #[getter]
    fn old_tag(&self) -> Option<(u8, u8)> {
        match self.0.store {
            Some(Tag::Old { material, color }) => Some((material, color)),
            _ => None,
        }
    }
}

/// Python view of [`Session`]. Every method can raise `CoreError`.
#[pyclass(name = "Session")]
#[derive(Default)]
struct PySession(Session);

impl PySession {
    /// Runs `call`; after a panic there is no active reading and the panic text
    /// is returned.
    fn guard<T>(&mut self, call: impl FnOnce(&mut Session) -> T) -> Result<T, String> {
        // A panic can leave the session half changed. That is harmless, because
        // the state of the reading is dropped right after it.
        let session = &mut self.0;
        catch_unwind(AssertUnwindSafe(|| call(session))).map_err(|payload| {
            self.0.abort();
            panic_text(&*payload)
        })
    }

    /// Like `guard`, with the panic as a Python exception.
    fn run<T>(&mut self, call: impl FnOnce(&mut Session) -> T) -> PyResult<T> {
        self.guard(call).map_err(CoreError::new_err)
    }
}

/// `panic!` delivers a `&str` or, with format arguments, a `String`.
fn panic_text(payload: &(dyn Any + Send)) -> String {
    if let Some(text) = payload.downcast_ref::<&str>() {
        (*text).to_owned()
    } else if let Some(text) = payload.downcast_ref::<String>() {
        text.clone()
    } else {
        "panic without text".to_owned()
    }
}

#[pymethods]
impl PySession {
    #[new]
    fn new() -> Self {
        Self::default()
    }

    /// Returns `(id, message)`; the message concerns the reading replaced, if any.
    fn start(&mut self, label: String, slot: String, now: f64) -> PyResult<(u64, Option<String>)> {
        self.run(|s| s.start(label, slot, now))
    }

    /// The first query is done. Returns whether the reading is still active.
    fn started(&mut self, id: u64, now: f64) -> PyResult<bool> {
        self.run(|s| s.started(id, now))
    }

    /// The timer has expired at `now`.
    fn poll(&mut self, id: u64, now: f64) -> PyResult<PyActions> {
        self.run(|s| s.poll(id, now)).map(PyActions)
    }

    /// Result of the query requested by the poll at time `polled`.
    #[pyo3(signature = (id, polled, data))]
    fn reading(&mut self, id: u64, polled: f64, data: Option<&[u8]>) -> PyResult<PyActions> {
        self.run(|s| s.reading(id, polled, data)).map(PyActions)
    }

    /// Ends the active reading. Returns its message, or `None` without one.
    fn stop(&mut self) -> PyResult<Option<String>> {
        self.run(Session::stop)
    }
}

/// Module initialization. The function name must equal the module name.
#[pymodule]
fn box_rfid_core(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add("CoreError", module.py().get_type::<CoreError>())?;
    module.add_class::<PySession>()?;
    module.add_class::<PyActions>()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_panic_ends_the_reading_and_returns_its_text() {
        let mut py = PySession::default();
        let start = |s: &mut Session| s.start("1A".into(), "slot0".into(), 0.0).0;
        let old = py.guard(start).unwrap();
        let fixed = py.guard(|_| -> () { panic!("deliberate test panic") });
        assert_eq!(fixed.unwrap_err(), "deliberate test panic");
        assert_eq!(py.guard(Session::stop), Ok(None), "the reading has ended");

        let formatted = py.guard(|_| -> () { panic!("deliberate {}", 2) });
        assert_eq!(formatted.unwrap_err(), "deliberate 2");
        let other = py.guard(|_| -> () { std::panic::panic_any(3) });
        assert_eq!(other.unwrap_err(), "panic without text");

        // The next reading works and is not confused with the earlier one.
        let new = py.guard(start).unwrap();
        assert_ne!(old, new);
        assert!(!py.guard(|s| s.poll(old, 0.0)).unwrap().query);
        assert!(py.guard(|s| s.poll(new, 0.0)).unwrap().query);
    }
}
