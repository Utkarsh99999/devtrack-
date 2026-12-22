from httpx import AsyncClient


async def test_liveness_returns_ok_and_request_id(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["request_id"] is not None
    assert response.headers["x-request-id"] == body["request_id"]


async def test_custom_request_id_is_propagated(client: AsyncClient) -> None:
    custom_id = "req_custom_trace_123"
    response = await client.get("/health", headers={"X-Request-ID": custom_id})

    assert response.status_code == 200
    assert response.headers["x-request-id"] == custom_id
    assert response.json()["request_id"] == custom_id


async def test_app_info_follows_api_envelope(client: AsyncClient) -> None:
    response = await client.get("/api/v1/info")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["name"] == "DevTrack API"
    assert body["data"]["api_prefix"] == "/api/v1"
    assert body["data"]["environment"] == "test"


async def test_not_found_returns_standard_error_envelope(client: AsyncClient) -> None:
    response = await client.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "HTTP_404"
    assert body["error"]["request_id"] is not None
