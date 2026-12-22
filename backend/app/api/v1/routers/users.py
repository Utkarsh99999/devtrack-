from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, status
from sqlalchemy import func, or_, select

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.security import hash_password, verify_password
from app.dependencies.auth import CurrentUserDep, SystemAdminDep
from app.dependencies.common import DBSessionDep, PaginationDep
from app.models.user import User
from app.schemas.auth import UserSummary
from app.schemas.common import ApiResponse
from app.schemas.user import (
    AdminCreateUserRequest,
    AssignSystemRoleRequest,
    ChangePasswordRequest,
    UpdateProfileRequest,
)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=ApiResponse[list[UserSummary]], summary="Search and list users")
async def list_users(
    db: DBSessionDep,
    _current_user: CurrentUserDep,
    pagination: PaginationDep,
    search: str | None = Query(default=None, max_length=100),
    is_active: bool | None = Query(default=None),
) -> ApiResponse[list[UserSummary]]:
    query = select(User)
    count_query = select(func.count(User.id))

    if search:
        pattern = f"%{search.strip()}%"
        cond = or_(User.full_name.ilike(pattern), User.email.ilike(pattern))
        query = query.where(cond)
        count_query = count_query.where(cond)
    if is_active is not None:
        query = query.where(User.is_active == is_active)
        count_query = count_query.where(User.is_active == is_active)

    total = (await db.execute(count_query)).scalar_one()
    result = await db.execute(
        query.order_by(User.created_at.desc()).offset(pagination.offset).limit(pagination.limit)
    )
    users = [UserSummary.model_validate(u) for u in result.scalars().all()]
    return ApiResponse(
        data=users,
        meta={"total": total, "page": pagination.page, "page_size": pagination.page_size},
    )


@router.post(
    "",
    response_model=ApiResponse[UserSummary],
    status_code=status.HTTP_201_CREATED,
    summary="Create a user (system admin only)",
)
async def create_user_admin(
    payload: AdminCreateUserRequest,
    db: DBSessionDep,
    _admin: SystemAdminDep,
) -> ApiResponse[UserSummary]:
    email_normalized = payload.email.lower()
    exists = (
        await db.execute(select(User.id).where(User.email == email_normalized))
    ).scalar_one_or_none()
    if exists is not None:
        raise ConflictError("Email already registered.", error_code="EMAIL_EXISTS")

    user = User(
        email=email_normalized,
        full_name=payload.full_name,
        password_hash=await hash_password(payload.password),
        system_role=payload.system_role,
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return ApiResponse(data=UserSummary.model_validate(user))


@router.patch(
    "/me",
    response_model=ApiResponse[UserSummary],
    summary="Update current user profile",
)
async def update_my_profile(
    payload: UpdateProfileRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[UserSummary]:
    if payload.full_name is not None:
        current_user.full_name = payload.full_name
    if payload.bio is not None:
        current_user.bio = payload.bio
    if payload.avatar_url is not None:
        current_user.avatar_url = payload.avatar_url

    await db.commit()
    await db.refresh(current_user)
    return ApiResponse(data=UserSummary.model_validate(current_user))


@router.post(
    "/me/change-password",
    response_model=ApiResponse[dict[str, str]],
    summary="Change current user password",
)
async def change_password(
    payload: ChangePasswordRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[dict[str, str]]:
    if not await verify_password(payload.current_password, current_user.password_hash):
        raise BadRequestError("Current password is incorrect.", error_code="WRONG_PASSWORD")

    current_user.password_hash = await hash_password(payload.new_password)
    await db.commit()
    return ApiResponse(data={"message": "Password updated successfully."})


@router.get("/{user_id}", response_model=ApiResponse[UserSummary], summary="Get user by ID")
async def get_user(
    user_id: uuid.UUID,
    db: DBSessionDep,
    _current_user: CurrentUserDep,
) -> ApiResponse[UserSummary]:
    user = await db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.", error_code="USER_NOT_FOUND")
    return ApiResponse(data=UserSummary.model_validate(user))


@router.patch(
    "/{user_id}/role",
    response_model=ApiResponse[UserSummary],
    summary="Assign system role (system admin only)",
)
async def assign_system_role(
    user_id: uuid.UUID,
    payload: AssignSystemRoleRequest,
    db: DBSessionDep,
    _admin: SystemAdminDep,
) -> ApiResponse[UserSummary]:
    user = await db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.", error_code="USER_NOT_FOUND")
    user.system_role = payload.system_role
    await db.commit()
    await db.refresh(user)
    return ApiResponse(data=UserSummary.model_validate(user))


@router.post(
    "/{user_id}/deactivate",
    response_model=ApiResponse[UserSummary],
    summary="Deactivate a user (system admin only)",
)
async def deactivate_user(
    user_id: uuid.UUID,
    db: DBSessionDep,
    admin: SystemAdminDep,
) -> ApiResponse[UserSummary]:
    if user_id == admin.id:
        raise BadRequestError(
            "You cannot deactivate your own account.", error_code="SELF_DEACTIVATE"
        )
    user = await db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.", error_code="USER_NOT_FOUND")
    user.is_active = False
    await db.commit()
    await db.refresh(user)
    return ApiResponse(data=UserSummary.model_validate(user))
