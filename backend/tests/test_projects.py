"""Project management and GitHub URL validation tests."""

from fastapi.testclient import TestClient


def _auth_headers(client: TestClient, email: str = "dev@shieldstack.dev") -> dict[str, str]:
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Dev User",
            "email": email,
            "password": "Password123!",
        },
    )
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_create_list_get_delete_project(client: TestClient) -> None:
    """Valid GitHub project CRUD should work and normalize canonical URL."""
    headers = _auth_headers(client)

    create_res = client.post(
        "/api/projects",
        headers=headers,
        json={
            "name": "Demo Vuln App",
            "github_url": "https://github.com/octocat/Hello-World.git/",
            "description": "Sample repository",
        },
    )
    assert create_res.status_code == 201
    project = create_res.json()
    assert project["github_url"] == "https://github.com/octocat/Hello-World"

    list_res = client.get("/api/projects", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    get_res = client.get(f"/api/projects/{project['id']}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Demo Vuln App"

    # Another user cannot read or delete this project
    other_headers = _auth_headers(client, email="other@shieldstack.dev")
    assert client.get(f"/api/projects/{project['id']}", headers=other_headers).status_code == 404
    assert client.delete(f"/api/projects/{project['id']}", headers=other_headers).status_code == 404

    del_res = client.delete(f"/api/projects/{project['id']}", headers=headers)
    assert del_res.status_code == 204
    assert client.get("/api/projects", headers=headers).json() == []


def test_reject_invalid_github_urls(client: TestClient) -> None:
    """Non-HTTPS, non-GitHub, or malformed URLs must be rejected."""
    headers = _auth_headers(client)
    invalid_urls = [
        "http://github.com/octocat/Hello-World",
        "https://gitlab.com/octocat/Hello-World",
        "git@github.com:octocat/Hello-World.git",
        "https://github.com/only-owner",
        "https://github.com/octocat/Hello-World?token=abc",
        "file:///etc/passwd",
    ]
    for url in invalid_urls:
        res = client.post(
            "/api/projects",
            headers=headers,
            json={"name": "Bad Repo", "github_url": url},
        )
        assert res.status_code == 422, f"Expected 422 for {url}, got {res.status_code}"
