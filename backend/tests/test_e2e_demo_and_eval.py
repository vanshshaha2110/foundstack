def test_aditya_15_step_end_to_end_demonstration_and_evaluation(client):
    """
    Verifies all 15 steps of Section 21 (Required End-to-End Demonstration for Founder Aditya)
    plus Section 20 (Comparative Evaluation Benchmark).
    """
    # Step 1: Seed Aditya's demo startup (Budget: ₹5,00,000, Launch deadline: 90 days, Team: 2 developers)
    seed_resp = client.post("/demo/seed-aditya?run_initial_workflow=false")
    assert seed_resp.status_code == 200
    seed_data = seed_resp.json()
    token = seed_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    startup_id = seed_data["startup_id"]

    startup = client.get(f"/startups/{startup_id}", headers=headers).json()
    assert startup["budget"] == 500000.0
    assert startup["currency"] == "INR"
    assert startup["launch_deadline_days"] == 90
    assert startup["team_size"] == 2
    assert startup["is_demo"] is True

    # Step 2 & 3: Ask "Can we launch the MVP in 90 days?" -> Routes to CTO, CFO, Product (pm), and CMO
    req_resp = client.post(
        f"/startups/{startup_id}/requests",
        headers=headers,
        json={"prompt": "Can we launch the MVP in 90 days?"},
    )
    assert req_resp.status_code == 201
    workflow = req_resp.json()
    assert set(workflow["selected_agents"]) == {"cto", "cfo", "pm", "cmo"}
    assert workflow["meeting_required"] is True

    # Step 4 & 5: Individual structured recommendations from all 4 MVP agents
    assert len(workflow["agent_runs"]) == 4
    roles_ran = {r["agent_role"] for r in workflow["agent_runs"]}
    assert roles_ran == {"cto", "cfo", "pm", "cmo"}

    # Step 6: Genuine conflicts detected using provided constraints and actual agent outputs
    conflicts = workflow["conflicts"]
    assert len(conflicts) >= 2
    conflict_types = {c["conflict_type"] for c in conflicts}
    assert "budget_violation" in conflict_types
    assert "timeline_conflict" in conflict_types

    # Step 7, 8, 9, 10: Executive meeting created with agenda, positions, objections, revisions, and final recommendation
    meeting_id = workflow["meeting_id"]
    assert meeting_id is not None
    meeting = client.get(f"/meetings/{meeting_id}", headers=headers).json()
    assert len(meeting["agenda"]) == 4
    assert len(meeting["participants"]) == 4
    event_types = {e["event_type"] for e in meeting["events"]}
    assert "agenda_created" in event_types
    assert "initial_position" in event_types
    assert "objection_raised" in event_types
    assert "proposal_revision" in event_types
    assert "synthesis_recommendation" in event_types
    assert len(meeting["unresolved_dissent"]) >= 1
    assert meeting["final_recommendation"]

    # Step 11 & 12: Aditya approves the recommendation -> creates real database tasks
    decision_id = workflow["decision_id"]
    assert decision_id is not None
    approve_resp = client.post(
        f"/decisions/{decision_id}/approve",
        headers=headers,
        json={
            "reason": "Aditya approves Option B: Lock P0 scope, Day-65 UI freeze, cap pre-launch marketing at ₹95,000, and keep ₹50,000 contingency reserve."
        },
    )
    assert approve_resp.status_code == 200
    approved_decision = approve_resp.json()
    assert approved_decision["status"] == "approved"
    assert len(approved_decision["resulting_tasks"]) == 6

    # Step 13: Re-fetch tasks & dashboard (simulating application refresh) and confirm tasks remain persisted
    tasks_after_refresh = client.get(f"/tasks?startup_id={startup_id}", headers=headers).json()
    assert len(tasks_after_refresh) == 6
    # Update one task status to in_progress
    first_task_id = tasks_after_refresh[0]["id"]
    patch_task = client.patch(
        f"/tasks/{first_task_id}",
        headers=headers,
        json={"status": "in_progress"},
    )
    assert patch_task.status_code == 200
    assert patch_task.json()["status"] == "in_progress"

    # Step 14: Show the approved decision in Organizational Memory
    decision_memories = client.get(
        f"/memory?startup_id={startup_id}&memory_type=approved_decision",
        headers=headers,
    ).json()
    assert len(decision_memories) >= 1
    assert decision_memories[0]["source_id"] == decision_id
    assert decision_memories[0]["verification_status"] == "approved_authority"

    # Step 15: Show the associated audit trail
    audit_logs = client.get(f"/audit?startup_id={startup_id}", headers=headers).json()
    audit_event_types = {a["event_type"] for a in audit_logs}
    assert "orchestrator.request.received" in audit_event_types
    assert "agent.run.completed" in audit_event_types
    assert "conflict.detected" in audit_event_types
    assert "meeting.completed_awaiting_approval" in audit_event_types
    assert "decision.approved" in audit_event_types
    assert "memory.decision_recorded" in audit_event_types

    # Verify Comparative Evaluation Framework (Config A vs Config B vs Config C)
    eval_runs = client.get("/evaluation/runs", headers=headers).json()
    assert len(eval_runs) >= 1
    latest_eval = eval_runs[0]
    assert latest_eval["scenario_count"] == 60
    assert (
        latest_eval["config_c_metrics"]["constraint_adherence"]
        > latest_eval["config_a_metrics"]["constraint_adherence"]
    )
    assert (
        latest_eval["config_c_metrics"]["conflict_detection_rate"]
        > latest_eval["config_a_metrics"]["conflict_detection_rate"]
    )
