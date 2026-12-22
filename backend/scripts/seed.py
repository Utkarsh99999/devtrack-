"""Idempotent seed script creating realistic DevTrack demo data.

Run inside container:
    docker compose exec api python -m scripts.seed
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from app.core.security import hash_password
from app.db.session import dispose_engine, get_session_factory
from app.models.activity import ActivityLog, Notification
from app.models.organization import Organization, OrganizationMember
from app.models.project import Project, ProjectMember
from app.models.task import Label, Task, TaskComment
from app.models.user import User
from sqlalchemy import select

DEMO_PASSWORD = "Password123!"


async def seed() -> None:
    session_factory = get_session_factory()
    now = datetime.now(UTC)

    async with session_factory() as db:
        existing_org = (
            await db.execute(select(Organization).where(Organization.slug == "acme-engineering"))
        ).scalar_one_or_none()
        if existing_org is not None:
            print("Seed data already exists — skipping.")
            return

        users_spec = [
            ("owner@devtrack.local", "Aarav Sharma", "admin"),
            ("admin@devtrack.local", "Priya Patel", "user"),
            ("dev@devtrack.local", "Rohan Verma", "user"),
            ("viewer@devtrack.local", "Maya Nair", "user"),
        ]
        pw_hash = await hash_password(DEMO_PASSWORD)
        users: dict[str, User] = {}
        for email, full_name, sys_role in users_spec:
            u = User(
                email=email,
                password_hash=pw_hash,
                full_name=full_name,
                system_role=sys_role,
                is_active=True,
                bio=f"DevTrack demo account ({full_name})",
            )
            db.add(u)
            users[email] = u
        await db.flush()

        org = Organization(
            name="Acme Engineering",
            slug="acme-engineering",
            description="Product engineering workspace for DevTrack demo.",
            owner_id=users["owner@devtrack.local"].id,
        )
        db.add(org)
        await db.flush()

        role_map = {
            "owner@devtrack.local": "owner",
            "admin@devtrack.local": "admin",
            "dev@devtrack.local": "member",
            "viewer@devtrack.local": "viewer",
        }
        for email, role in role_map.items():
            db.add(
                OrganizationMember(
                    organization_id=org.id,
                    user_id=users[email].id,
                    role=role,
                    joined_at=now,
                )
            )

        lbl_backend = Label(organization_id=org.id, name="backend", color_hex="#4f46e5")
        lbl_frontend = Label(organization_id=org.id, name="frontend", color_hex="#0ea5e9")
        lbl_bug = Label(organization_id=org.id, name="bug", color_hex="#ef4444")
        db.add_all([lbl_backend, lbl_frontend, lbl_bug])
        await db.flush()

        proj_api = Project(
            organization_id=org.id,
            key="API",
            name="Core API Platform",
            description="FastAPI, PostgreSQL, Redis & Celery backend services.",
            status="active",
            created_by_id=users["owner@devtrack.local"].id,
        )
        proj_web = Project(
            organization_id=org.id,
            key="WEB",
            name="Angular SaaS Portal",
            description="Responsive frontend workspace and Kanban board.",
            status="active",
            created_by_id=users["admin@devtrack.local"].id,
        )
        db.add_all([proj_api, proj_web])
        await db.flush()

        for proj in (proj_api, proj_web):
            for email in ("owner@devtrack.local", "admin@devtrack.local", "dev@devtrack.local"):
                db.add(
                    ProjectMember(
                        project_id=proj.id,
                        user_id=users[email].id,
                        role="lead" if email.startswith("owner") else "member",
                        added_at=now,
                    )
                )

        tasks_data = [
            (
                proj_api,
                1,
                "Implement JWT refresh rotation",
                "done",
                "high",
                "owner@devtrack.local",
                now - timedelta(days=2),
                now - timedelta(days=1),
                [lbl_backend],
            ),
            (
                proj_api,
                2,
                "Add composite index for cursor pagination",
                "in_progress",
                "urgent",
                "dev@devtrack.local",
                now - timedelta(days=1),
                None,
                [lbl_backend],
            ),
            (
                proj_api,
                3,
                "Configure Celery deadline reminder beat job",
                "in_review",
                "medium",
                "admin@devtrack.local",
                now + timedelta(days=2),
                None,
                [lbl_backend],
            ),
            (
                proj_api,
                4,
                "Fix 404 error envelope on unmatched routes",
                "done",
                "high",
                "dev@devtrack.local",
                now - timedelta(days=3),
                now - timedelta(days=2),
                [lbl_backend, lbl_bug],
            ),
            (
                proj_web,
                1,
                "Build Kanban task board view",
                "in_progress",
                "high",
                "admin@devtrack.local",
                now + timedelta(days=4),
                None,
                [lbl_frontend],
            ),
            (
                proj_web,
                2,
                "Add AuthInterceptor refresh token flow",
                "todo",
                "urgent",
                "dev@devtrack.local",
                now + timedelta(days=1),
                None,
                [lbl_frontend],
            ),
            (
                proj_web,
                3,
                "Wire CSV report download button",
                "backlog",
                "low",
                "owner@devtrack.local",
                now + timedelta(days=7),
                None,
                [lbl_frontend],
            ),
        ]
        created_tasks = []
        for proj, num, title, status, prio, assignee_email, due, completed, lbls in tasks_data:
            t = Task(
                project_id=proj.id,
                organization_id=org.id,
                issue_number=num,
                title=title,
                description=f"Seeded task for {proj.name}.",
                status=status,
                priority=prio,
                assignee_id=users[assignee_email].id,
                reporter_id=users["owner@devtrack.local"].id,
                due_date=due,
                completed_at=completed,
                labels=lbls,
            )
            db.add(t)
            created_tasks.append(t)
        await db.flush()

        db.add(
            TaskComment(
                task_id=created_tasks[1].id,
                author_id=users["owner@devtrack.local"].id,
                body="Index `(created_at, id)` verified in Alembic migration.",
            )
        )
        db.add(
            Notification(
                user_id=users["owner@devtrack.local"].id,
                organization_id=org.id,
                type="system",
                title="Welcome to DevTrack",
                message="Your Acme Engineering workspace is seeded and ready.",
                is_read=False,
                created_at=now,
            )
        )
        db.add(
            ActivityLog(
                organization_id=org.id,
                actor_id=users["owner@devtrack.local"].id,
                entity_type="organization",
                entity_id=org.id,
                action="workspace.seeded",
                metadata_json={"projects": 2, "tasks": len(created_tasks)},
                created_at=now,
            )
        )
        await db.commit()
        print("Seeded Acme Engineering demo workspace successfully.")
        print(f"Demo accounts (password: {DEMO_PASSWORD}): owner/admin/dev/viewer@devtrack.local")

    await dispose_engine()


if __name__ == "__main__":
    asyncio.run(seed())
