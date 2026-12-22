from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, status
from redis.asyncio import Redis
from sqlalchemy import select, update

from app.core.exceptions import BadRequestError, ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.dependencies.auth import CurrentUserDep
from app.dependencies.common import DBSessionDep, SettingsDep
from app.models.user import RefreshToken, User
from app.schemas.auth import (
    AuthTokenResponse,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserSummary,
)
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


async def _issue_token_pair(
    db: DBSessionDep,
    settings: SettingsDep,
    user: User,
    *,
    family_id: uuid.UUID | None = None,
) -> AuthTokenResponse:
    access_token, expires_in = create_access_token(
        user.id,
        extra_claims={"email": user.email, "role": user.system_role},
    )
    raw_refresh = generate_opaque_token()
    now = datetime.now(UTC)

    db_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        family_id=family_id or uuid.uuid4(),
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        created_at=now,
    )
    db.add(db_token)
    await db.flush()

    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=expires_in,
        user=UserSummary.model_validate(user),
    )


@router.post(
    "/register",
    response_model=ApiResponse[AuthTokenResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def register(
    payload: RegisterRequest,
    db: DBSessionDep,
    settings: SettingsDep,
) -> ApiResponse[AuthTokenResponse]:
    email_normalized = payload.email.lower()
    existing = await db.execute(select(User.id).where(User.email == email_normalized))
    if existing.scalar_one_or_none() is not None:
        raise ConflictError("An account with this email already exists.", error_code="EMAIL_EXISTS")

    user = User(
        email=email_normalized,
        password_hash=await hash_password(payload.password),
        full_name=payload.full_name,
        system_role="user",
        is_active=True,
    )
    db.add(user)
    await db.flush()

    tokens = await _issue_token_pair(db, settings, user)
    await db.commit()
    return ApiResponse(data=tokens)


@router.post(
    "/login",
    response_model=ApiResponse[AuthTokenResponse],
    summary="Authenticate with email and password",
)
async def login(
    payload: LoginRequest,
    db: DBSessionDep,
    settings: SettingsDep,
) -> ApiResponse[AuthTokenResponse]:
    result = await db.execute(select(User).where(User.email == payload.email.lower()))
    user = result.scalar_one_or_none()
    if user is None or not await verify_password(payload.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password.", error_code="INVALID_CREDENTIALS")
    if not user.is_active:
        raise UnauthorizedError("Account is deactivated.", error_code="USER_INACTIVE")

    tokens = await _issue_token_pair(db, settings, user)
    await db.commit()
    return ApiResponse(data=tokens)


@router.post(
    "/refresh",
    response_model=ApiResponse[AuthTokenResponse],
    summary="Rotate refresh token (with token-family reuse detection)",
)
async def refresh_tokens(
    payload: RefreshRequest,
    db: DBSessionDep,
    settings: SettingsDep,
) -> ApiResponse[AuthTokenResponse]:
    token_hash = hash_token(payload.refresh_token)
    result = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    stored = result.scalar_one_or_none()
    now = datetime.now(UTC)

    if stored is None:
        raise UnauthorizedError("Invalid refresh token.", error_code="INVALID_REFRESH_TOKEN")

    if stored.revoked_at is not None:
        # Reuse detected: revoke entire family immediately.
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == stored.family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await db.commit()
        raise UnauthorizedError(
            "Refresh token has already been used or revoked.",
            error_code="REFRESH_TOKEN_REUSED",
        )

    if stored.expires_at < now:
        raise UnauthorizedError("Refresh token expired.", error_code="REFRESH_TOKEN_EXPIRED")

    user = await db.get(User, stored.user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User account inactive.", error_code="USER_INACTIVE")

    stored.revoked_at = now
    tokens = await _issue_token_pair(db, settings, user, family_id=stored.family_id)
    await db.commit()
    return ApiResponse(data=tokens)


@router.post(
    "/logout",
    response_model=ApiResponse[dict[str, str]],
    summary="Revoke the provided refresh token",
)
async def logout(payload: RefreshRequest, db: DBSessionDep) -> ApiResponse[dict[str, str]]:
    token_hash = hash_token(payload.refresh_token)
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.token_hash == token_hash, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    await db.commit()
    return ApiResponse(data={"message": "Logged out successfully."})


@router.post(
    "/forgot-password",
    response_model=ApiResponse[ForgotPasswordResponse],
    summary="Request a password reset token (stored hashed in Redis with 30m TTL)",
)
async def forgot_password(
    payload: ForgotPasswordRequest,
    db: DBSessionDep,
    settings: SettingsDep,
) -> ApiResponse[ForgotPasswordResponse]:
    result = await db.execute(select(User).where(User.email == payload.email.lower()))
    user = result.scalar_one_or_none()
    debug_token: str | None = None

    if user is not None and user.is_active:
        raw_token = generate_opaque_token(32)
        redis_client = Redis.from_url(settings.redis_url)
        try:
            await redis_client.setex(f"pwreset:{hash_token(raw_token)}", 1800, str(user.id))
        finally:
            await redis_client.aclose()
        if settings.environment in {"development", "test"}:
            debug_token = raw_token

    return ApiResponse(
        data=ForgotPasswordResponse(
            message="If an account matches that email, a password reset link has been sent.",
            debug_reset_token=debug_token,
        )
    )


@router.post(
    "/reset-password",
    response_model=ApiResponse[dict[str, str]],
    summary="Reset password using a valid one-time reset token",
)
async def reset_password(
    payload: ResetPasswordRequest,
    db: DBSessionDep,
    settings: SettingsDep,
) -> ApiResponse[dict[str, str]]:
    key = f"pwreset:{hash_token(payload.reset_token)}"
    redis_client = Redis.from_url(settings.redis_url)
    try:
        user_id_bytes = await redis_client.get(key)
        if user_id_bytes is None:
            raise BadRequestError(
                "Invalid or expired reset token.", error_code="INVALID_RESET_TOKEN"
            )
        await redis_client.delete(key)
    finally:
        await redis_client.aclose()

    user = await db.get(User, uuid.UUID(user_id_bytes.decode("utf-8")))
    if user is None:
        raise BadRequestError("User not found.", error_code="USER_NOT_FOUND")

    user.password_hash = await hash_password(payload.new_password)
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    await db.commit()
    return ApiResponse(data={"message": "Password reset successfully."})


@router.get("/me", response_model=ApiResponse[UserSummary], summary="Get current user profile")
async def get_me(current_user: CurrentUserDep) -> ApiResponse[UserSummary]:
    return ApiResponse(data=UserSummary.model_validate(current_user))
