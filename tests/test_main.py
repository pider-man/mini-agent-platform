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
    assert response.status_code == 201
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
    assert response.status_code == 201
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

def test_run_agent_with_invalid_model(client: TestClient):
    # Create agent
    agent_res = client.post(
        "/agents/",
        json={"name": "Test Agent", "role": "Tester"},
        headers=HEADERS
    )
    agent_id = agent_res.json()["id"]

    # Run it
    response = client.post(
        f"/agents/{agent_id}/run",
        json={"task": "Test task", "model": "invalid-model-name"},
        headers=HEADERS
    )
    assert response.status_code == 422  # Validation error
    assert "model" in response.json()["detail"][0]["loc"]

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
    assert res_a.status_code == 201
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

def test_filter_agents_by_tool_name(client: TestClient):
    headers = {"x-tenant-id": "filter-test-tenant"}
    
    # Create tools
    tool1_res = client.post(
        "/tools/",
        json={"name": "WebSearch", "description": "Search the web"},
        headers=headers
    )
    tool1_id = tool1_res.json()["id"]
    
    tool2_res = client.post(
        "/tools/",
        json={"name": "DataAnalyzer", "description": "Analyze data"},
        headers=headers
    )
    tool2_id = tool2_res.json()["id"]
    
    # Create agents with different tools
    client.post(
        "/agents/",
        json={"name": "Search Agent", "role": "Searcher", "tool_ids": [tool1_id]},
        headers=headers
    )
    
    client.post(
        "/agents/",
        json={"name": "Analyzer Agent", "role": "Analyst", "tool_ids": [tool2_id]},
        headers=headers
    )
    
    client.post(
        "/agents/",
        json={"name": "Hybrid Agent", "role": "Multi-tool", "tool_ids": [tool1_id, tool2_id]},
        headers=headers
    )
    
    # Filter by WebSearch tool
    response = client.get("/agents/?tool_name=WebSearch", headers=headers)
    assert response.status_code == 200
    agents = response.json()
    agent_names = [a["name"] for a in agents]
    
    # Should return agents that use WebSearch
    assert "Search Agent" in agent_names
    assert "Hybrid Agent" in agent_names
    assert "Analyzer Agent" not in agent_names

def test_filter_tools_by_agent_name(client: TestClient):
    headers = {"x-tenant-id": "tool-filter-tenant"}
    
    # Create tools
    tool1_res = client.post(
        "/tools/",
        json={"name": "EmailTool", "description": "Send emails"},
        headers=headers
    )
    tool1_id = tool1_res.json()["id"]
    
    tool2_res = client.post(
        "/tools/",
        json={"name": "CalendarTool", "description": "Manage calendar"},
        headers=headers
    )
    tool2_id = tool2_res.json()["id"]
    
    # Create agents with different tools
    client.post(
        "/agents/",
        json={"name": "Assistant Agent", "role": "Assistant", "tool_ids": [tool1_id, tool2_id]},
        headers=headers
    )
    
    client.post(
        "/agents/",
        json={"name": "Email Agent", "role": "Email Manager", "tool_ids": [tool1_id]},
        headers=headers
    )
    
    # Filter tools by agent name
    response = client.get("/tools/?agent_name=Assistant Agent", headers=headers)
    assert response.status_code == 200
    tools = response.json()
    tool_names = [t["name"] for t in tools]
    
    # Should return all tools used by Assistant Agent
    assert "EmailTool" in tool_names
    assert "CalendarTool" in tool_names
    
    # Filter by Email Agent (should only return EmailTool)
    response2 = client.get("/tools/?agent_name=Email Agent", headers=headers)
    assert response2.status_code == 200
    tools2 = response2.json()
    assert len(tools2) == 1
    assert tools2[0]["name"] == "EmailTool"
