def _create_founder_startup(client, email="orch@foundstack.io"):
    reg = client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": "Vikram Rao",
        },
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    startup = client.post(
        "/startups",
        headers=headers,
        json={
            "name": "ShipFast B2B",
            "problem_statement": "Manual vendor procurement workflows for mid-market manufacturers.",
            "business_idea": "Automated RFQ and supplier invoice matching SaaS.",
            "target_users": "Manufacturing procurement heads",
            "budget": 500000,
            "currency": "INR",
            "launch_deadline_days": 90,
            "team_size": 2,
            "mvp_scope": [
                "Supplier onboarding",
                "RFQ matching engine",
                "Invoice ledger",
                "Enterprise ERP connector",
                "Native mobile app",
            ],
            "constraints_and_risks": ["₹5,00,000 budget cap", "90-day deadline", "2 developers"],
        },
    ).json()
    return headers, startup["id"]


def test_meeting_round_limits_events_and_approval_idempotency(client):
    headers, startup_id = _create_founder_startup(client, "meeting_test@foundstack.io")

    # 1. Manual meeting creation with bounded max_rounds=2
    m_resp = client.post(
        "/meetings",
        headers=headers,
        json={
            "startup_id": startup_id,
            "title": "Q1 Budget & Scope Arbitration",
            "objective": "Align 90-day scope and budget across CTO, CFO, PM, and CMO.",
            "decision_to_make": "Approve trimmed MVP scope and marketing budget cap.",
            "participant_roles": ["cto", "cfo", "pm", "cmo"],
            "max_rounds": 2,
        },
    )
    assert m_resp.status_code == 201
    m_data = m_resp.json()
    assert m_data["max_rounds"] == 2
    assert m_data["rounds_completed"] == 2
    assert len(m_data["participants"]) == 4
    assert len(m_data["events"]) >= 6
    assert len(m_data["unresolved_dissent"]) >= 1
    decision_id = m_data["decision_id"]
    assert decision_id is not None

    # 2. Verify SSE stream returns genuine persisted events
    sse_resp = client.get(f"/meetings/{m_data['id']}/stream", headers=headers)
    assert sse_resp.status_code == 200
    assert "event: meeting_event" in sse_resp.text

    # 3. Verify that creating a task BEFORE founder approval is rejected (400 Bad Request)
    premature_task = client.post(
        "/tasks",
        headers=headers,
        json={
            "startup_id": startup_id,
            "decision_id": decision_id,
            "title": "Unauthorized pre-approval task",
            "description": "Should fail because decision is awaiting_approval",
            "owner_role": "cto",
            "due_date": "2026-12-01",
            "estimated_days": 5,
            "priority": "high",
        },
    )
    assert premature_task.status_code == 400
    assert "Only founder-approved decisions may create tasks" in premature_task.json()["detail"]

    # 4. Approve the decision with an Idempotency-Key
    app_1 = client.post(
        f"/decisions/{decision_id}/approve",
        headers={**headers, "Idempotency-Key": "idem-approve-001"},
        json={"reason": "Approved Option B (Phased P0 MVP + 10% Contingency Reserve)."},
    )
    assert app_1.status_code == 200
    d_approved = app_1.json()
    assert d_approved["status"] == "approved"
    assert d_approved["idempotent_replay"] is False
    created_task_count = len(d_approved["resulting_tasks"])
    assert created_task_count >= 4

    # 5. Retry approval with the same or different request -> must NOT duplicate tasks!
    app_2 = client.post(
        f"/decisions/{decision_id}/approve",
        headers={**headers, "Idempotency-Key": "idem-approve-001"},
        json={"reason": "Retried approval network request."},
    )
    assert app_2.status_code == 200
    assert app_2.json()["idempotent_replay"] is True
    assert len(app_2.json()["resulting_tasks"]) == created_task_count

    all_tasks = client.get(f"/tasks?startup_id={startup_id}", headers=headers).json()
    assert len(all_tasks) == created_task_count


def test_decision_rejection_and_memory_supersession(client):
    headers, startup_id = _create_founder_startup(client, "reject_mem@foundstack.io")

    # Create a single-agent request -> produces a decision awaiting_approval
    req_resp = client.post(
        f"/startups/{startup_id}/requests",
        headers=headers,
        json={"prompt": "What pricing tiers and monthly burn rate should we set?"},
    ).json()
    decision_id = req_resp["decision_id"]

    # Reject the decision
    rej_resp = client.post(
        f"/decisions/{decision_id}/reject",
        headers=headers,
        json={"reason": "Pricing tier is too low for mid-market enterprise buyers."},
    )
    assert rej_resp.status_code == 200
    assert rej_resp.json()["status"] == "rejected"
    assert len(rej_resp.json()["resulting_tasks"]) == 0

    # Rejected decision must NOT create an authoritative approved_decision memory
    memories = client.get(
        f"/memory?startup_id={startup_id}&memory_type=approved_decision",
        headers=headers,
    ).json()
    assert len(memories) == 0

    # Test founder fact creation & supersession in Organizational Memory
    fact_1 = client.post(
        "/memory",
        headers=headers,
        json={
            "startup_id": startup_id,
            "memory_type": "founder_preference",
            "title": "Cloud Hosting Preference",
            "content": "Prefer AWS Mumbai region for data residency.",
            "verification_status": "founder_provided",
        },
    )
    assert fact_1.status_code == 201
    fact_1_id = fact_1.json()["id"]

    # Supersede fact_1 with fact_2
    fact_2 = client.post(
        "/memory",
        headers=headers,
        json={
            "startup_id": startup_id,
            "memory_type": "founder_preference",
            "title": "Cloud Hosting Preference (Updated)",
            "content": "Prefer Managed PostgreSQL + Railway/Render for lower DevOps overhead.",
            "verification_status": "verified_fact",
            "supersedes_id": fact_1_id,
        },
    )
    assert fact_2.status_code == 201
    assert fact_2.json()["supersedes_id"] == fact_1_id

    all_prefs = client.get(
        f"/memory?startup_id={startup_id}&memory_type=founder_preference&include_superseded=true",
        headers=headers,
    ).json()
    by_id = {m["id"]: m for m in all_prefs}
    assert by_id[fact_1_id]["approval_status"] == "superseded"
    assert by_id[fact_1_id]["superseded_by_id"] == fact_2.json()["id"]
    assert by_id[fact_2.json()["id"]]["approval_status"] == "approved"
