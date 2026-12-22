from httpx import AsyncClient


async def test_validate_transition_success_normalizes_labels_and_sets_completed_at(
    client: AsyncClient,
) -> None:
    payload = {
        "task_id": " dev-42 ",
        "title": "  Add refresh token rotation  ",
        "current_status": "in_progress",
        "target_status": "done",
        "actor_id": "u-1",
        "actor_role": "member",
        "project_member_ids": ["u-1", "u-2"],
        "assignee_id": "u-2",
        "labels": [" Backend ", "API", "api"],
    }

    response = await client.post("/api/v1/workflow/tasks/validate-transition", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["task_id"] == "DEV-42"
    assert data["previous_status"] == "in_progress"
    assert data["new_status"] == "done"
    assert data["completed_at"] is not None
    assert data["labels"] == ["api", "backend"]
    assert data["audit"]["action"] == "task.status_changed"
    assert body["meta"]["request_id"] is not None


async def test_validate_transition_blocks_extra_fields(client: AsyncClient) -> None:
    payload = {
        "task_id": "DEV-1",
        "title": "Strict schema test",
        "current_status": "todo",
        "target_status": "in_progress",
        "actor_id": "u-1",
        "actor_role": "member",
        "unexpected_field": "should fail",
    }

    response = await client.post("/api/v1/workflow/tasks/validate-transition", json=payload)

    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"


async def test_validate_transition_rejects_done_without_completed_at(client: AsyncClient) -> None:
    payload = {
        "task_id": "DEV-2",
        "title": "Reopen without timestamp",
        "current_status": "done",
        "target_status": "in_progress",
        "actor_id": "u-1",
        "actor_role": "member",
    }

    response = await client.post("/api/v1/workflow/tasks/validate-transition", json=payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_validate_transition_rejects_viewer_role(client: AsyncClient) -> None:
    payload = {
        "task_id": "DEV-3",
        "title": "Viewer blocked",
        "current_status": "todo",
        "target_status": "in_progress",
        "actor_id": "u-9",
        "actor_role": "viewer",
    }

    response = await client.post("/api/v1/workflow/tasks/validate-transition", json=payload)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "INSUFFICIENT_ROLE"


async def test_validate_transition_rejects_non_member_assignee(client: AsyncClient) -> None:
    payload = {
        "task_id": "DEV-4",
        "title": "Invalid assignee",
        "current_status": "todo",
        "target_status": "in_progress",
        "actor_id": "u-1",
        "actor_role": "member",
        "project_member_ids": ["u-1"],
        "assignee_id": "outsider-99",
    }

    response = await client.post("/api/v1/workflow/tasks/validate-transition", json=payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "ASSIGNEE_NOT_PROJECT_MEMBER"


async def test_sort_by_priority_applies_pagination_dependency(client: AsyncClient) -> None:
    payload = {
        "tasks": [
            {"task_id": "T-1", "title": "Low", "priority": "low"},
            {"task_id": "T-2", "title": "Urgent", "priority": "urgent"},
            {"task_id": "T-3", "title": "High", "priority": "high"},
        ],
        "descending": True,
    }

    response = await client.post(
        "/api/v1/workflow/tasks/sort-by-priority?page=1&page_size=2",
        json=payload,
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["ordered_task_ids"] == ["T-2", "T-3", "T-1"]
    assert data["priority_counts"] == {"low": 1, "medium": 0, "high": 1, "urgent": 1}
    assert data["total"] == 3
    assert len(data["items"]) == 2
    assert data["items"][0]["task_id"] == "T-2"
