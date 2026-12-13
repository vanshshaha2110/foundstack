def test_registration_login_and_validation_errors(client):
    # 1. Invalid email / short password -> 422 validation error
    bad_reg = client.post(
        "/auth/register",
        json={"email": "invalid", "password": "short", "full_name": "A"},
    )
    assert bad_reg.status_code == 422

    # 2. Valid registration
    reg_resp = client.post(
        "/auth/register",
        json={
            "email": "priya@venture.in",
            "password": "StrongPassword!123",
            "full_name": "Priya Nair",
            "organization_name": "Nair AI Labs",
        },
    )
    assert reg_resp.status_code == 201
    data = reg_resp.json()
    assert data["access_token"]
    assert data["user"]["email"] == "priya@venture.in"
    assert data["organization_name"] == "Nair AI Labs"

    # 3. Duplicate registration -> 409 Conflict
    dup_resp = client.post(
        "/auth/register",
        json={
            "email": "priya@venture.in",
            "password": "StrongPassword!123",
            "full_name": "Priya Nair",
        },
    )
    assert dup_resp.status_code == 409

    # 4. Login with wrong password -> 401
    bad_login = client.post(
        "/auth/login",
        json={"email": "priya@venture.in", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # 5. Valid login
    login_resp = client.post(
        "/auth/login",
        json={"email": "priya@venture.in", "password": "StrongPassword!123"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    # 6. Protected /auth/me check
    me_resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["full_name"] == "Priya Nair"


def test_startup_crud_and_cross_tenant_isolation(client):
    # Register Founder A (Tenant A)
    resp_a = client.post(
        "/auth/register",
        json={
            "email": "founder_a@tenanta.com",
            "password": "PasswordTenantA!1",
            "full_name": "Founder A",
            "organization_name": "Tenant A Org",
        },
    )
    token_a = resp_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # Register Founder B (Tenant B)
    resp_b = client.post(
        "/auth/register",
        json={
            "email": "founder_b@tenantb.com",
            "password": "PasswordTenantB!1",
            "full_name": "Founder B",
            "organization_name": "Tenant B Org",
        },
    )
    token_b = resp_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Founder A creates a startup
    create_resp = client.post(
        "/startups",
        headers=headers_a,
        json={
            "name": "AlphaPay SaaS",
            "tagline": "Instant B2B invoice settlements",
            "problem_statement": "Delayed B2B invoice reconciliation for regional suppliers.",
            "business_idea": "Automated invoice verification and instant settlement SaaS.",
            "target_users": "Indian SMB wholesalers",
            "target_market": "India FinTech",
            "current_stage": "mvp_build",
            "budget": 500000,
            "currency": "INR",
            "launch_deadline_days": 90,
            "team_size": 2,
            "available_skills": ["Python", "Next.js"],
            "business_goals": ["Launch in 90 days"],
            "mvp_scope": ["Auth", "Ledger", "Dashboard"],
            "constraints_and_risks": ["2 developers only", "₹5,00,000 hard cap"],
        },
    )
    assert create_resp.status_code == 201
    startup_a_id = create_resp.json()["id"]

    # Founder A retrieves startup & updates profile
    get_a = client.get(f"/startups/{startup_a_id}", headers=headers_a)
    assert get_a.status_code == 200
    assert get_a.json()["name"] == "AlphaPay SaaS"

    patch_a = client.patch(
        f"/startups/{startup_a_id}",
        headers=headers_a,
        json={"team_size": 3, "budget": 600000},
    )
    assert patch_a.status_code == 200
    assert patch_a.json()["team_size"] == 3
    assert patch_a.json()["budget"] == 600000

    # STRICT CROSS-TENANT ISOLATION CHECK: Founder B attempts to read or modify Founder A's startup
    get_by_b = client.get(f"/startups/{startup_a_id}", headers=headers_b)
    assert get_by_b.status_code == 403

    patch_by_b = client.patch(
        f"/startups/{startup_a_id}",
        headers=headers_b,
        json={"name": "Hijacked Startup"},
    )
    assert patch_by_b.status_code == 403

    dash_by_b = client.get(f"/startups/{startup_a_id}/dashboard", headers=headers_b)
    assert dash_by_b.status_code == 403

    # Founder B's startup list must be empty
    list_by_b = client.get("/startups", headers=headers_b)
    assert list_by_b.status_code == 200
    assert len(list_by_b.json()) == 0
