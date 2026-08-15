def test_response_contains_request_id(client):
    response = client.get("/api/v1/health/live")
    assert response.headers["X-Request-ID"]


def test_request_id_is_preserved(client):
    response = client.get("/api/v1/health/live", HTTP_X_REQUEST_ID="req-from-client")
    assert response.headers["X-Request-ID"] == "req-from-client"


def test_unknown_api_route_uses_error_envelope(client):
    response = client.get("/api/v1/not-found")
    assert response.status_code == 404
    assert set(response.json()) == {"code", "message", "details", "request_id"}
    assert response.json()["code"] == "not_found"
