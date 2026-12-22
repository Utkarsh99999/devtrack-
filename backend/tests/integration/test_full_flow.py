from __future__ import annotations

import uuid

from app.db.session import dispose_engine
from httpx import AsyncClient


async def test_end_to_end_full_platform_flow(client: AsyncClient) -> None:
    """Tests Auth -> Refresh Rotation -> Org Isolation -> Projects -> Tasks ->
    Comments -> Attachments -> Dashboard -> Notifications -> Reports CSV.
    """
    await dispose_engine()
    suffix = uuid.uuid4().hex[:8]
    owner_email = f"owner_{suffix}@example.com"
    member_email = f"member_{suffix}@example.com"
    outsider_email = f"outsider_{suffix}@example.com"
    password = "StrongPassword123!"

    # 1. Register owner, member, outsider
    r_owner = await client.post(
        "/api/v1/auth/register",
        json={"email": owner_email, "password": password, "full_name": "Test Owner"},
    )
    assert r_owner.status_code == 201, r_owner.text
    owner_tokens = r_owner.json()["data"]
    owner_id = owner_tokens["user"]["id"]
    owner_headers = {"Authorization": f"Bearer {owner_tokens['access_token']}"}

    r_member = await client.post(
        "/api/v1/auth/register",
        json={"email": member_email, "password": password, "full_name": "Test Member"},
    )
    assert r_member.status_code == 201
    member_tokens = r_member.json()["data"]
    member_id = member_tokens["user"]["id"]
    member_headers = {"Authorization": f"Bearer {member_tokens['access_token']}"}

    r_outsider = await client.post(
        "/api/v1/auth/register",
        json={"email": outsider_email, "password": password, "full_name": "Outsider User"},
    )
    assert r_outsider.status_code == 201
    outsider_headers = {"Authorization": f"Bearer {r_outsider.json()['data']['access_token']}"}

    # 2. Refresh token rotation & reuse detection
    r_refresh = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": owner_tokens["refresh_token"]},
    )
    assert r_refresh.status_code == 200
    owner_headers = {"Authorization": f"Bearer {r_refresh.json()['data']['access_token']}"}

    r_reuse = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": owner_tokens["refresh_token"]},
    )
    assert r_reuse.status_code == 401
    assert r_reuse.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"

    # 3. Create organization
    r_org = await client.post(
        "/api/v1/organizations",
        headers=owner_headers,
        json={"name": f"Org {suffix}", "description": "Integration test org"},
    )
    assert r_org.status_code == 201
    org_id = r_org.json()["data"]["id"]

    # Outsider must NOT access private org
    r_blocked = await client.get(f"/api/v1/organizations/{org_id}", headers=outsider_headers)
    assert r_blocked.status_code == 403

    # 4. Invite & accept member
    r_invite = await client.post(
        f"/api/v1/organizations/{org_id}/invitations",
        headers=owner_headers,
        json={"email": member_email, "role": "member"},
    )
    assert r_invite.status_code == 201
    invite_token = r_invite.json()["data"]["debug_invite_token"]
    assert invite_token is not None

    r_accept = await client.post(
        f"/api/v1/organizations/invitations/{invite_token}/accept",
        headers=member_headers,
    )
    assert r_accept.status_code == 200

    # 5. Create project & verify non-project-member assignee is rejected
    r_proj = await client.post(
        f"/api/v1/organizations/{org_id}/projects",
        headers=owner_headers,
        json={"key": "IT", "name": "Integration Project"},
    )
    assert r_proj.status_code == 201
    project_id = r_proj.json()["data"]["id"]

    r_bad_task = await client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=owner_headers,
        json={"title": "Invalid assignee task", "assignee_id": member_id},
    )
    assert r_bad_task.status_code == 422
    assert r_bad_task.json()["error"]["code"] == "ASSIGNEE_NOT_PROJECT_MEMBER"

    # Add member to project, then assign task
    r_add_pm = await client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=owner_headers,
        json={"user_id": member_id, "role": "member"},
    )
    assert r_add_pm.status_code == 201

    r_task = await client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=owner_headers,
        json={
            "title": "Build full-stack platform",
            "priority": "urgent",
            "assignee_id": member_id,
            "labels": [" Backend ", "API", "api"],
        },
    )
    assert r_task.status_code == 201
    task_id = r_task.json()["data"]["id"]
    assert r_task.json()["data"]["issue_key"] == "IT-1"
    assert sorted(lbl["name"] for lbl in r_task.json()["data"]["labels"]) == ["api", "backend"]

    # 6. Transition task to in_progress -> done (completed_at set)
    r_upd1 = await client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=member_headers,
        json={"status": "in_progress"},
    )
    assert r_upd1.status_code == 200
    assert r_upd1.json()["data"]["completed_at"] is None

    r_upd2 = await client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=member_headers,
        json={"status": "done"},
    )
    assert r_upd2.status_code == 200
    assert r_upd2.json()["data"]["completed_at"] is not None

    # 7. Offset + cursor pagination & search
    r_list = await client.get(
        f"/api/v1/projects/{project_id}/tasks?search=platform&page=1&page_size=10",
        headers=owner_headers,
    )
    assert r_list.status_code == 200
    assert r_list.json()["meta"]["total"] == 1

    # 8. Comments
    r_comment = await client.post(
        f"/api/v1/tasks/{task_id}/comments",
        headers=owner_headers,
        json={"body": "Looks great!"},
    )
    assert r_comment.status_code == 201

    # 9. Attachment upload & authorized download
    r_upload = await client.post(
        f"/api/v1/tasks/{task_id}/attachments",
        headers=owner_headers,
        files={"file": ("notes.txt", b"hello devtrack", "text/plain")},
    )
    assert r_upload.status_code == 201
    att_id = r_upload.json()["data"]["id"]

    r_dl = await client.get(f"/api/v1/attachments/{att_id}/download", headers=member_headers)
    assert r_dl.status_code == 200
    assert r_dl.content == b"hello devtrack"

    r_dl_denied = await client.get(
        f"/api/v1/attachments/{att_id}/download", headers=outsider_headers
    )
    assert r_dl_denied.status_code == 403

    # 10. Dashboard SQL aggregations
    r_dash = await client.get(f"/api/v1/organizations/{org_id}/dashboard", headers=owner_headers)
    assert r_dash.status_code == 200
    dash = r_dash.json()["data"]
    assert dash["total_projects"] == 1
    assert dash["total_tasks"] == 1
    assert dash["completed_tasks"] == 1

    # 11. Notifications
    r_notif = await client.get("/api/v1/notifications", headers=member_headers)
    assert r_notif.status_code == 200
    assert r_notif.json()["meta"]["unread_count"] >= 1

    # 12. Streaming CSV export
    r_csv = await client.get(
        f"/api/v1/reports/organizations/{org_id}/tasks/export-csv",
        headers=owner_headers,
    )
    assert r_csv.status_code == 200
    assert "text/csv" in r_csv.headers["content-type"]
    assert "Build full-stack platform" in r_csv.text

    # 13. Activity log
    r_act = await client.get(f"/api/v1/organizations/{org_id}/activity", headers=owner_headers)
    assert r_act.status_code == 200
    assert len(r_act.json()["data"]) >= 3

    # Ensure owner user ID is valid UUID string
    assert uuid.UUID(owner_id)
    await dispose_engine()
