from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import decode_access_token
from app.dependencies.common import DBSessionDep
from app.models.organization import OrganizationMember
from app.models.project import Project, ProjectMember
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    db: DBSessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
    """Authenticate Bearer JWT access token and load active user from PostgreSQL."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing bearer token.", error_code="MISSING_TOKEN")

    payload = decode_access_token(credentials.credentials)
    try:
        user_id = uuid.UUID(str(payload["sub"]))
    except ValueError as exc:
        raise UnauthorizedError("Invalid token subject.", error_code="INVALID_TOKEN") from exc

    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError(
            "User account not found or deactivated.", error_code="USER_INACTIVE"
        )
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


async def require_system_admin(current_user: CurrentUserDep) -> User:
    if current_user.system_role != "admin":
        raise ForbiddenError("System administrator role required.", error_code="ADMIN_REQUIRED")
    return current_user


SystemAdminDep = Annotated[User, Depends(require_system_admin)]


async def get_org_membership(
    db: AsyncSession,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
) -> OrganizationMember:
    """Verify the user belongs to the target organization (multi-tenant isolation)."""
    result = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.user_id == user_id,
        )
    )
    membership = result.scalar_one_or_none()
    if membership is None:
        raise ForbiddenError(
            "You do not have access to this organization.",
            error_code="ORG_ACCESS_DENIED",
        )
    return membership


async def ensure_org_role(
    db: AsyncSession,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    allowed_roles: set[str],
) -> OrganizationMember:
    membership = await get_org_membership(db, organization_id, user_id)
    if membership.role not in allowed_roles:
        raise ForbiddenError(
            f"Organization role '{membership.role}' is not authorized for this action.",
            error_code="INSUFFICIENT_ORG_ROLE",
            details={"required": sorted(allowed_roles)},
        )
    return membership


async def get_project_with_access(
    db: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
) -> tuple[Project, OrganizationMember, bool]:
    """Return `(project, org_membership, is_project_member)` after enforcing org isolation."""
    project = await db.get(Project, project_id)
    if project is None:
        raise NotFoundError("Project not found.", error_code="PROJECT_NOT_FOUND")

    membership = await get_org_membership(db, project.organization_id, user_id)
    pm_result = await db.execute(
        select(ProjectMember.id).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )
    is_project_member = pm_result.scalar_one_or_none() is not None
    return project, membership, is_project_member
