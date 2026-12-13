from datetime import date, timedelta


def _create_startup_session(client, email="proactive@foundstack.io"):
    reg = client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": "Meera Kulkarni",
            "organization_name": "Proactive Labs",
        },
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    startup = client.post(
        "/startups",
        headers=headers,
        json={
            "name": "MetricFlow SaaS",
            "problem_statement": "Founders lack automated visibility into budget drift and task slippage.",
            "business_idea": "Automated startup operations and financial governance copilot.",
            "target_users": "Seed-stage SaaS founders",
            "budget": 400000,
            "currency": "INR",
            "launch_deadline_days": 90,
            "team_size": 2,
            "mvp_scope": ["Auth", "Metrics Ledger", "Alerts", "Mobile App", "Custom BI"],
            "constraints_and_risks": ["₹4,00,000 budget cap", "2 developers"],
        },
    ).json()
    return headers, startup["id"]


def test_milestone_9_proactive_workflow_alerts(client):
    headers, startup_id = _create_startup_session(client, "m9_alerts@foundstack.io")

    # 1. Initial scope-pressure proactive condition (5 MVP features with 2 devs and no approved plan yet)
    init_alerts = client.get(f"/startups/{startup_id}/proactive-alerts", headers=headers)
    assert init_alerts.status_code == 200
    assert init_alerts.json()["alerts_count"] >= 1

    # 2. Submit & approve a decision so we can create an overdue task test condition
    req = client.post(
        f"/startups/{startup_id}/requests",
        headers=headers,
        json={"prompt": "Can we launch the MVP in 90 days?"},
    ).json()
    decision_id = req["decision_id"]

    app_resp = client.post(
        f"/decisions/{decision_id}/approve",
        headers=headers,
        json={"reason": "Approved Option B for Milestone 9 verification."},
    )
    assert app_resp.status_code == 200
    tasks = app_resp.json()["resulting_tasks"]
    assert len(tasks) >= 4

    # 3. Create test condition: mark a task overdue + reduce remaining budget below 15%
    overdue_date = (date.today() - timedelta(days=3)).isoformat()
    client.patch(
        f"/tasks/{tasks[0]['id']}",
        headers=headers,
        json={"due_date": overdue_date, "status": "blocked"},
    )
    client.patch(
        f"/startups/{startup_id}",
        headers=headers,
        json={"remaining_budget": 20000},
    )

    # 4. Run proactive check -> must raise justified alerts & persist audit event
    check_resp = client.post(f"/startups/{startup_id}/proactive-check", headers=headers)
    assert check_resp.status_code == 200
    data = check_resp.json()
    assert data["status"] == "alerts_raised"
    categories = {a["category"] for a in data["alerts"]}
    assert "schedule_slippage" in categories
    assert "execution_blocker" in categories
    assert "budget_reserve_alert" in categories

    audit = client.get(f"/audit?startup_id={startup_id}&event_type=proactive", headers=headers).json()
    assert any(a["event_type"] == "proactive.alert.raised" for a in audit)


def test_shared_memory_grounding_extended_agents_and_revision_loop(client):
    headers, startup_id = _create_startup_session(client, "shared_brain@foundstack.io")

    # Add founder preference into shared startup brain
    mem = client.post(
        "/memory",
        headers=headers,
        json={
            "startup_id": startup_id,
            "memory_type": "founder_preference",
            "title": "Zero Paid Ads Before Day 60",
            "content": "Focus exclusively on organic design-partner onboarding until staging freeze.",
            "verification_status": "founder_provided",
        },
    )
    assert mem.status_code == 201

    # Invoke extended agents (ceo, sales, hr)
    ext_req = client.post(
        f"/startups/{startup_id}/requests",
        headers=headers,
        json={
            "prompt": "Align hiring, sales pipeline, and strategic milestones",
            "requested_agents": ["ceo", "sales", "hr"],
            "force_meeting": True,
        },
    )
    assert ext_req.status_code == 201
    ext_data = ext_req.json()
    assert set(ext_data["selected_agents"]) == {"ceo", "sales", "hr"}
    assert ext_data["meeting_id"] is not None

    # Verify revision-and-rerun workflow from Decision Center
    first_decision_id = ext_data["decision_id"]
    rerun = client.post(
        f"/decisions/{first_decision_id}/revise-and-rerun",
        headers=headers,
        json={"reason": "Add explicit weekly milestone check-ins for the 2-developer team."},
    )
    assert rerun.status_code == 200
    new_workflow = rerun.json()
    assert new_workflow["decision_id"] != first_decision_id

    old_dec = client.get(f"/decisions/{first_decision_id}", headers=headers).json()
    assert old_dec["status"] == "revision_requested"


def test_100_scenario_evaluation_all_slide_14_metrics(client):
    headers, startup_id = _create_startup_session(client, "eval100@foundstack.io")

    eval_resp = client.post(
        "/evaluation/run",
        headers=headers,
        json={"startup_id": startup_id, "scenario_limit": 100},
    )
    assert eval_resp.status_code == 201
    ev = eval_resp.json()
    assert ev["scenario_count"] == 100
    assert len(ev["scenario_outcomes"]) == 100

    required_keys = {
        "constraint_adherence",
        "conflict_detection_rate",
        "evidence_quality",
        "decision_completeness",
        "task_validity",
        "tool_reliability",
        "workflow_completion",
        "latency_ms",
        "estimated_cost_usd",
    }
    assert required_keys.issubset(ev["config_a_metrics"].keys())
    assert required_keys.issubset(ev["config_b_metrics"].keys())
    assert required_keys.issubset(ev["config_c_metrics"].keys())
    assert ev["config_c_metrics"]["constraint_adherence"] > ev["config_a_metrics"]["constraint_adherence"]
    assert ev["config_c_metrics"]["decision_completeness"] > ev["config_b_metrics"]["decision_completeness"]
