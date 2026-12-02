def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_projects_list_empty(client):
    response = client.get("/api/projects")
    assert response.status_code == 200
    assert response.json() == []
