#![forbid(unsafe_code)]
use serde_json::{json, Value};
use std::collections::BTreeMap;

const SENSOR: &str = "filament_switch_sensor filament_switch_sensor";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Slot {
    Box(u8),
    NoBox,
    NoSync,
    Missing,
    Invalid,
}

impl Slot {
    fn parse(value: Option<&Value>, sync: bool) -> Self {
        match value {
            None => Self::Missing,
            Some(v) => match v.as_str() {
                Some("slot0") => Self::Box(0),
                Some("slot1") => Self::Box(1),
                Some("slot2") => Self::Box(2),
                Some("slot3") => Self::Box(3),
                Some("slot16") if !sync => Self::NoBox,
                Some("slot-1") if sync => Self::NoSync,
                _ => Self::Invalid,
            },
        }
    }

    fn label(self) -> &'static str {
        match self {
            Self::Box(0) => "slot0",
            Self::Box(1) => "slot1",
            Self::Box(2) => "slot2",
            Self::Box(3) => "slot3",
            Self::Box(_) => "unsupported",
            Self::NoBox => "slot16",
            Self::NoSync => "slot-1",
            Self::Missing => "missing",
            Self::Invalid => "invalid",
        }
    }

    fn valid(self) -> bool {
        matches!(self, Self::Box(_) | Self::NoBox | Self::NoSync)
    }
}

// Reported flags in the reference host are booleans or 0/1. No coercion of
// strings, nulls or unrelated integers; a missing field is not false.
fn flag(v: Option<&Value>) -> Option<bool> {
    let v = v?;
    v.as_bool().or_else(|| match v.as_i64() {
        Some(0) => Some(false),
        Some(1) => Some(true),
        _ => None,
    })
}

fn lookup<'a>(v: &'a Value, path: &[&str]) -> Option<&'a Value> {
    path.iter().try_fold(v, |node, key| node.get(*key))
}

fn empty_array(v: Option<&Value>) -> bool {
    v.and_then(Value::as_array).is_some_and(Vec::is_empty)
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct Finding {
    code: &'static str,
    evidence: String,
}

fn finding(code: &'static str, evidence: impl Into<String>) -> Finding {
    Finding {
        code,
        evidence: evidence.into(),
    }
}

#[derive(Default)]
pub struct Analyzer {
    streaks: BTreeMap<(&'static str, String), u64>,
    previous_eventtime: Option<f64>,
}

impl Analyzer {
    pub fn gap(&mut self, reason: &'static str) -> Value {
        self.streaks.clear();
        self.previous_eventtime = None;
        json!({"status":"gap","reason":reason})
    }

    /// Input must be a complete query response or one existing monitor_box
    /// record, not a notification/delta. All findings are observations or
    /// candidates, never a physical diagnosis or a correction request.
    pub fn sample(&mut self, input: &Value) -> Value {
        if input.get("error").is_some() {
            return self.gap("capture_error");
        }
        let (status, eventtime) = if let Some(result) = input.get("result") {
            (
                result.get("status"),
                result.get("eventtime").and_then(Value::as_f64),
            )
        } else {
            (
                input.get("status"),
                input.get("eventtime").and_then(Value::as_f64),
            )
        };
        let Some(status) = status.filter(|v| v.is_object()) else {
            return self.gap("missing_full_status");
        };
        if let (Some(last), Some(current)) = (self.previous_eventtime, eventtime) {
            if current == last {
                // A repeated exact Moonraker eventtime is not new evidence.
                self.streaks.clear();
                return json!({"status":"gap","reason":"duplicate_eventtime"});
            }
            if current < last {
                self.streaks.clear();
            }
        }
        if eventtime.is_none() != self.previous_eventtime.is_none() {
            self.streaks.clear();
        }
        self.previous_eventtime = eventtime;

        let raw_saved = lookup(status, &["save_variables", "variables"]);
        let legacy_saved = status.get("saved");
        // Never merge one representation with another.
        if raw_saved.is_some() && legacy_saved.is_some() {
            return self.gap("ambiguous_saved_representation");
        }
        let saved = raw_saved.or(legacy_saved).filter(|v| v.is_object());
        let Some(saved) = saved else {
            return self.gap("missing_cached_variables");
        };
        if saved.get("box_count").and_then(Value::as_i64) != Some(1)
            || flag(saved.get("enable_box")) != Some(true)
        {
            return self.gap("one_enabled_box_not_established");
        }

        let readiness = match lookup(status, &["webhooks", "state"]).and_then(Value::as_str) {
            Some("ready") => "ready",
            Some(_) => return self.gap("klipper_not_ready"),
            None => "unknown",
        };
        let print_state = lookup(status, &["print_stats", "state"]).and_then(Value::as_str);
        let print_label = match print_state {
            Some("printing") => "printing",
            Some("standby" | "complete" | "cancelled") => "inactive",
            Some("paused") => "paused",
            _ => "unknown",
        };
        let extras = status.get("box_extras").unwrap_or(&Value::Null);
        let controller = status.get("multi_color_controller").unwrap_or(&Value::Null);
        let task = controller.get("task").unwrap_or(&Value::Null);
        let op = controller.get("operation").unwrap_or(&Value::Null);
        let box_state = controller.get("box").unwrap_or(&Value::Null);
        let toolchange = flag(extras.get("is_tool_change"));
        let task_paused = flag(task.get("is_paused"));
        let quiescent = toolchange == Some(false)
            && flag(op.get("box_button_state")) == Some(false)
            && flag(op.get("operate_state")) == Some(false)
            && op.get("active_slot").and_then(Value::as_str) == Some("slot16")
            && task.get("flow_id").is_some_and(Value::is_null)
            && empty_array(task.get("current_queue"))
            && task.get("current_step").and_then(Value::as_str) == Some("")
            && task_paused == Some(false);
        let loaded = Slot::parse(extras.get("loaded_slot"), false);
        let ctrl_loaded = Slot::parse(box_state.get("loaded_slot"), false);
        let live_last = Slot::parse(extras.get("last_load_slot"), false);
        // monitor_box.py uses dict.get and therefore emits null for both
        // absent keys and explicit None. Treat those legacy nulls as unknown.
        let cached = |key| {
            saved
                .get(key)
                .filter(|v| legacy_saved.is_none() || !v.is_null())
        };
        let cached_last = Slot::parse(cached("last_load_slot"), false);
        let sync = Slot::parse(cached("slot_sync"), true);
        let hub = match flag(box_state.get("b_endstop_state")) {
            Some(false) => "indicated_filament",
            Some(true) => "indicated_empty",
            None => "unknown",
        };
        let filament_enabled = flag(lookup(status, &[SENSOR, "enabled"]));
        let filament_present = flag(lookup(status, &[SENSOR, "filament_detected"]));
        let commanded_feed = lookup(status, &["motion_report", "live_extruder_velocity"])
            .and_then(Value::as_f64)
            .map(|v| v > 0.0);
        let retry_unload = saved
            .get("retry_step")
            .and_then(Value::as_str)
            .is_some_and(|s| s.starts_with("EXTRUDER_UNLOAD"));
        let mut findings = Vec::new();

        // Missing data is distinguished from explicit empty/invalid markers.
        for (code, value) in [
            ("invalid_extras_loaded_slot", loaded),
            ("invalid_controller_loaded_slot", ctrl_loaded),
            ("invalid_live_last_load_slot", live_last),
            ("invalid_cached_last_load_slot", cached_last),
            ("invalid_cached_slot_sync", sync),
        ] {
            if value == Slot::Invalid {
                findings.push(finding(code, "outside_reference_slot_domain"));
            }
        }
        // Compare corresponding logical fields only when all known operation
        // markers agree the controller is quiescent. No such comparisons on
        // active/paused flows, partial or ambiguous task states.
        if quiescent && matches!(print_label, "printing" | "inactive") {
            if loaded.valid() && ctrl_loaded.valid() && loaded != ctrl_loaded {
                findings.push(finding(
                    "loaded_slot_views_differ",
                    format!("{} vs {}", loaded.label(), ctrl_loaded.label()),
                ));
            }
            if live_last.valid() && cached_last.valid() && live_last != cached_last {
                findings.push(finding(
                    "last_load_slot_views_differ",
                    format!("{} vs {}", live_last.label(), cached_last.label()),
                ));
            }
            // Only a positively commanded extrusion sample; never measured flow.
            if print_label == "printing"
                && commanded_feed == Some(true)
                && matches!(loaded, Slot::Box(_))
            {
                if sync.valid() && loaded != sync {
                    findings.push(finding(
                        "printing_sync_candidate",
                        format!("loaded={} sync={}", loaded.label(), sync.label()),
                    ));
                }
                if hub == "indicated_empty" {
                    findings.push(finding("printing_hub_empty_candidate", loaded.label()));
                }
                if filament_enabled == Some(true) && filament_present == Some(false) {
                    findings.push(finding(
                        "printing_presence_absent_candidate",
                        loaded.label(),
                    ));
                }
            }
        }
        // F22: the known retained marker / unload context is an observation,
        // not a claim that the sensed hub is empty or the detector is bad.
        if matches!(print_label, "inactive" | "paused")
            && retry_unload
            && sync == Slot::NoSync
            && matches!(ctrl_loaded, Slot::Box(_))
            && ctrl_loaded == cached_last
            && hub == "indicated_filament"
        {
            findings.push(finding("retained_unload_context", ctrl_loaded.label()));
        }

        let mut next = BTreeMap::new();
        let mut reports = Vec::new();
        for f in findings {
            let key = (f.code, f.evidence);
            let count = self
                .streaks
                .get(&key)
                .copied()
                .unwrap_or(0)
                .saturating_add(1);
            reports.push(
                json!({"code":key.0,"evidence":key.1,"consecutive_samples":count,
                "repeated": count >= 3}),
            );
            next.insert(key, count);
        }
        self.streaks = next;
        json!({
            "status":"observed",
            "readiness":readiness,
            "eventtime":eventtime,
            "print_state":print_label,
            "controller_quiescent":quiescent,
            "loaded_slot":loaded.label(),
            "controller_loaded_slot":ctrl_loaded.label(),
            "live_last_load_slot":live_last.label(),
            "cached_last_load_slot":cached_last.label(),
            "cached_slot_sync":sync.label(),
            "hub_api":hub,
            "filament_sensor_enabled":filament_enabled,
            "filament_sensor_present":filament_present,
            "positive_commanded_extrusion":commanded_feed,
            "unload_retry_context":retry_unload,
            "findings":reports
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn ready() -> Value {
        json!({"result":{"eventtime":1.0,"status":{
            "webhooks":{"state":"ready"},"print_stats":{"state":"printing"},
            "box_extras":{"loaded_slot":"slot2","last_load_slot":"slot2","is_tool_change":0},
            "multi_color_controller":{
                "task":{"flow_id":null,"current_queue":[],"current_step":"","is_paused":false},
                "operation":{"box_button_state":0,"operate_state":0,"active_slot":"slot16"},
                "box":{"loaded_slot":"slot2","b_endstop_state":0}
            },
            "motion_report":{"live_extruder_velocity":1.1},
            "filament_switch_sensor filament_switch_sensor":{"enabled":true,"filament_detected":true},
            "save_variables":{"variables":{"box_count":1,"enable_box":1,"slot_sync":"slot2","last_load_slot":"slot2","retry_step":null}}
        }}})
    }
    fn s(v: &mut Value) -> &mut Value {
        &mut v["result"]["status"]
    }
    fn codes(v: &Value) -> Vec<&str> {
        v["findings"]
            .as_array()
            .unwrap()
            .iter()
            .map(|x| x["code"].as_str().unwrap())
            .collect()
    }
    #[test]
    fn normal_print_is_not_a_fault() {
        let v = Analyzer::default().sample(&ready());
        assert_eq!(v["hub_api"], "indicated_filament");
        assert_eq!(v["controller_quiescent"], true);
        assert!(codes(&v).is_empty());
    }
    #[test]
    fn known_invalid_empty_markers_are_not_neutral_sentinels() {
        let mut v = ready();
        s(&mut v)["box_extras"]["loaded_slot"] = json!("");
        s(&mut v)["save_variables"]["variables"]["last_load_slot"] = Value::Null;
        let r = Analyzer::default().sample(&v);
        assert_eq!(
            codes(&r),
            [
                "invalid_extras_loaded_slot",
                "invalid_cached_last_load_slot"
            ]
        );
    }
    #[test]
    fn omitted_fields_are_unknown_not_bad() {
        let mut v = ready();
        s(&mut v)["box_extras"]
            .as_object_mut()
            .unwrap()
            .remove("loaded_slot");
        s(&mut v)["multi_color_controller"]["box"]
            .as_object_mut()
            .unwrap()
            .remove("b_endstop_state");
        let r = Analyzer::default().sample(&v);
        assert_eq!(r["loaded_slot"], "missing");
        assert_eq!(r["hub_api"], "unknown");
        assert!(codes(&r).is_empty());
    }
    #[test]
    fn explicit_unsupported_markers_do_not_infer_hardware_fault() {
        let mut v = ready();
        s(&mut v)["save_variables"]["variables"]["slot_sync"] = json!("slot16");
        assert_eq!(
            codes(&Analyzer::default().sample(&v)),
            ["invalid_cached_slot_sync"]
        );
    }
    #[test]
    fn incomplete_or_busy_task_suppresses_cross_view_candidates() {
        let mut v = ready();
        s(&mut v)["multi_color_controller"]["box"]["loaded_slot"] = json!("slot1");
        s(&mut v)["box_extras"]["is_tool_change"] = json!(true);
        assert!(codes(&Analyzer::default().sample(&v)).is_empty());
        s(&mut v)["box_extras"]["is_tool_change"] = json!(false);
        s(&mut v)["multi_color_controller"]["task"]
            .as_object_mut()
            .unwrap()
            .remove("flow_id");
        assert!(codes(&Analyzer::default().sample(&v)).is_empty());
    }
    #[test]
    fn differing_same_field_views_are_candidates() {
        let mut v = ready();
        s(&mut v)["multi_color_controller"]["box"]["loaded_slot"] = json!("slot1");
        s(&mut v)["box_extras"]["last_load_slot"] = json!("slot3");
        assert_eq!(
            codes(&Analyzer::default().sample(&v)),
            ["loaded_slot_views_differ", "last_load_slot_views_differ"]
        );
    }
    #[test]
    fn f19_positive_feed_and_sensor_candidate_not_on_retraction() {
        let mut v = ready();
        s(&mut v)[SENSOR]["filament_detected"] = json!(false);
        s(&mut v)["multi_color_controller"]["box"]["b_endstop_state"] = json!(1);
        s(&mut v)["save_variables"]["variables"]["slot_sync"] = json!("slot1");
        let r = Analyzer::default().sample(&v);
        assert_eq!(
            codes(&r),
            [
                "printing_sync_candidate",
                "printing_hub_empty_candidate",
                "printing_presence_absent_candidate"
            ]
        );
        s(&mut v)["motion_report"]["live_extruder_velocity"] = json!(-1);
        assert!(codes(&Analyzer::default().sample(&v)).is_empty());
    }
    #[test]
    fn disabled_filament_switch_is_not_evidence_of_absence() {
        let mut v = ready();
        s(&mut v)[SENSOR]["enabled"] = json!(false);
        s(&mut v)[SENSOR]["filament_detected"] = json!(false);
        assert!(codes(&Analyzer::default().sample(&v)).is_empty());
    }
    #[test]
    fn retained_unload_pattern_matches_only_reference_polarity() {
        let mut v = ready();
        s(&mut v)["print_stats"]["state"] = json!("standby");
        s(&mut v)["multi_color_controller"]["task"]["is_paused"] = json!(true);
        s(&mut v)["save_variables"]["variables"]["slot_sync"] = json!("slot-1");
        s(&mut v)["save_variables"]["variables"]["retry_step"] = json!("EXTRUDER_UNLOAD2_1");
        assert_eq!(
            codes(&Analyzer::default().sample(&v)),
            ["retained_unload_context"]
        );
        s(&mut v)["multi_color_controller"]["box"]["b_endstop_state"] = json!(1);
        assert!(codes(&Analyzer::default().sample(&v)).is_empty());
    }
    #[test]
    fn gaps_reset_streak_and_duplicates_do_not_count() {
        let mut a = Analyzer::default();
        let mut v = ready();
        s(&mut v)["multi_color_controller"]["box"]["loaded_slot"] = json!("slot1");
        for i in 1..=3 {
            v["result"]["eventtime"] = json!(i);
            let r = a.sample(&v);
            assert_eq!(r["findings"][0]["consecutive_samples"], i);
            assert_eq!(r["findings"][0]["repeated"], i >= 3);
        }
        assert_eq!(a.sample(&v)["reason"], "duplicate_eventtime");
        assert_eq!(a.sample(&v)["reason"], "duplicate_eventtime");
        v["result"]["eventtime"] = json!(4);
        assert_eq!(a.sample(&v)["findings"][0]["consecutive_samples"], 1);
        assert_eq!(
            a.sample(&json!({"error":"private text"}))["reason"],
            "capture_error"
        );
        v["result"]["eventtime"] = json!(5);
        assert_eq!(a.sample(&v)["findings"][0]["consecutive_samples"], 1);
    }
    #[test]
    fn changed_evidence_or_clock_rollback_resets_streak() {
        let mut a = Analyzer::default();
        let mut v = ready();
        s(&mut v)["multi_color_controller"]["box"]["loaded_slot"] = json!("slot1");
        a.sample(&v);
        v["result"]["eventtime"] = json!(2);
        s(&mut v)["multi_color_controller"]["box"]["loaded_slot"] = json!("slot3");
        assert_eq!(a.sample(&v)["findings"][0]["consecutive_samples"], 1);
        v["result"]["eventtime"] = json!(0.5);
        assert_eq!(a.sample(&v)["findings"][0]["consecutive_samples"], 1);
    }
    #[test]
    fn legacy_null_has_ambiguous_meaning_not_an_invalid_marker() {
        let v = ready();
        let mut status = v["result"]["status"].clone();
        let mut saved = status["save_variables"]["variables"].clone();
        saved["last_load_slot"] = Value::Null;
        saved["slot_sync"] = Value::Null;
        status.as_object_mut().unwrap().remove("save_variables");
        status["saved"] = saved;
        let r = Analyzer::default().sample(&json!({"status":status}));
        assert_eq!(r["cached_last_load_slot"], "missing");
        assert_eq!(r["cached_slot_sync"], "missing");
        assert!(codes(&r).is_empty());
    }
    #[test]
    fn accepts_legacy_monitor_but_rejects_ambiguous_or_other_box_scope() {
        let mut v = ready();
        let mut status = s(&mut v).clone();
        let saved = status["save_variables"]["variables"].clone();
        status.as_object_mut().unwrap().remove("save_variables");
        status["saved"] = saved;
        status.as_object_mut().unwrap().remove("webhooks");
        assert_eq!(
            Analyzer::default().sample(&json!({"status":status}))["readiness"],
            "unknown"
        );
        status["saved"]["box_count"] = json!(2);
        assert_eq!(
            Analyzer::default().sample(&json!({"status":status}))["reason"],
            "one_enabled_box_not_established"
        );
        status["save_variables"] = json!({"variables":{}});
        assert_eq!(
            Analyzer::default().sample(&json!({"status":status}))["reason"],
            "ambiguous_saved_representation"
        );
    }
}
