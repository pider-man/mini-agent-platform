from fastapi.testclient import TestClient

# Header required for multi-tenancy
HEADERS = {"x-tenant-id": "test-tenant"}

def test_read_root(client: TestClient):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the Mini Agent Platform API. Go to /docs for Swagger UI."}

def test_create_tool(client: TestClient):
    response = client.post(
        "/tools/",
        json={"name": "Search", "description": "Google Search"},
        headers=HEADERS
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Search"
    assert "id" in data

def test_create_agent_with_tool(client: TestClient):
    # Create a tool first
    tool_res = client.post(
        "/tools/",
        json={"name": "Calculator", "description": "Math tool"},
        headers=HEADERS
    )
    tool_id = tool_res.json()["id"]

    # Create agent linked to that tool
    response = client.post(
        "/agents/",
        json={
            "name": "Math Whiz",
            "role": "Mathematician",
            "description": "Solves math",
            "tool_ids": [tool_id]
        },
        headers=HEADERS
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Math Whiz"
    assert len(data["tools"]) == 1
    assert data["tools"][0]["id"] == tool_id

def test_run_agent(client: TestClient):
    # Create agent
    agent_res = client.post(
        "/agents/",
        json={"name": "Runner", "role": "Helper"},
        headers=HEADERS
    )
    agent_id = agent_res.json()["id"]

    # Run it
    response = client.post(
        f"/agents/{agent_id}/run",
        json={"task": "Say hello", "model": "gpt-4o"},
        headers=HEADERS
    )
    assert response.status_code == 200
    data = response.json()
    assert "MOCK RESPONSE" in data["response"]
    assert data["model"] == "gpt-4o"

def test_rate_limit(client: TestClient):
    # Use a unique tenant ID for this test to start with a fresh counter
    limit_headers = {"x-tenant-id": "spammer-tenant"}
    
    # Create a dummy agent
    agent_res = client.post(
        "/agents/",
        json={"name": "Spam Bot", "role": "Bot"},
        headers=limit_headers
    )
    agent_id = agent_res.json()["id"]

    # Hit the endpoint 5 times
    for _ in range(5):
        res = client.post(
            f"/agents/{agent_id}/run",
            json={"task": "spam", "model": "gpt-4o"},
            headers=limit_headers
        )
        assert res.status_code == 200

    # The 6th time should fail
    res = client.post(
        f"/agents/{agent_id}/run",
        json={"task": "spam", "model": "gpt-4o"},
        headers=limit_headers
    )
    assert res.status_code == 429
    assert "Rate limit exceeded" in res.json()["detail"]

def test_missing_tenant_header(client: TestClient):
    response = client.get("/tools/")
    # Should fail because no header provided
    assert response.status_code == 422
    assert "Field required" in response.json()["detail"][0]["msg"]

def test_tenant_isolation(client: TestClient):
    # Tenant A creates an agent
    headers_a = {"x-tenant-id": "tenant-a"}
    res_a = client.post(
        "/agents/",
        json={"name": "Secret Agent", "role": "Spy"},
        headers=headers_a
    )
    assert res_a.status_code == 200
    agent_id = res_a.json()["id"]

    # Tenant B tries to read Tenant A's agent
    headers_b = {"x-tenant-id": "tenant-b"}
    res_b = client.get(f"/agents/{agent_id}", headers=headers_b)
    
    # MUST fail with 404 (Not Found)
    assert res_b.status_code == 404
    
    # Tenant B tries to list agents (should get empty list, not A's agent)
    list_b = client.get("/agents/", headers=headers_b)
    assert list_b.status_code == 200
    assert len(list_b.json()) == 0
