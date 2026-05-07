from core.report_schema import ensure_report_shape, validate_report_contract


def test_action_plan_object_normalizes_to_phase_array():
    report = ensure_report_shape(
        {
            "strategic_options": [{"option": "Test"}],
            "priority_matrix": [{"action": "Test action"}],
            "action_plan_90_days": {
                "days_1_30": ["validate offer"],
                "days_31_60": ["launch content"],
                "days_61_90": ["improve retention"],
            },
            "quality_gate": {},
        }
    )

    assert isinstance(report["action_plan_90_days"], list)
    assert [phase["phase"] for phase in report["action_plan_90_days"]] == [
        "Phase 1: Validation",
        "Phase 2: Content + Channel Launch",
        "Phase 3: Conversion / Retention",
    ]
    assert report["action_plan_90_days"][0]["key_actions"] == ["validate offer"]


def test_validate_report_contract_accepts_normalized_report():
    report = ensure_report_shape(
        {
            "strategic_options": [{"option": "Test"}],
            "priority_matrix": [{"action": "Test action"}],
            "action_plan_90_days": [{"phase": "Phase 1: Validation", "key_actions": ["validate offer"]}],
            "quality_gate": {},
        }
    )

    assert validate_report_contract(report) == []
