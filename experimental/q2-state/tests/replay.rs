use q2_state::Analyzer;
use serde_json::{json, Value};

#[test]
fn public_synthetic_trace_replays_expected_candidates() {
    let mut analyzer = Analyzer::default();
    let reports: Vec<Value> = include_str!("../fixtures/synthetic-trace.jsonl")
        .lines()
        .map(|line| analyzer.sample(&serde_json::from_str(line).unwrap()))
        .collect();
    assert_eq!(reports.len(), 8);
    assert_eq!(reports[0]["findings"], json!([]));
    assert_eq!(
        reports[3]["findings"],
        json!([{
            "code":"printing_sync_candidate","evidence":"loaded=slot2 sync=slot1",
            "consecutive_samples":3,"repeated":true
        }])
    );
    assert_eq!(reports[4]["findings"], json!([]));
    assert_eq!(reports[5]["findings"][0]["consecutive_samples"], 1);
    assert_eq!(reports[6]["status"], "gap");
    assert_eq!(reports[7]["findings"][0]["code"], "retained_unload_context");
}
