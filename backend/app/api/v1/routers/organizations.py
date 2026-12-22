from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.security import generate_opaque_token, hash_token
from app.dependencies.auth import CurrentUserDep, ensure_org_role, get_org_membership
from app.dependencies.common import DBSessionDep, SettingsDep
from app.models.organization import Invitation, Organization, OrganizationMember
from app.schemas.common import ApiResponse
from app.schemas.organization import (
    InvitationDTO,
    InviteMemberRequest,
    OrganizationCreateRequest,
    OrganizationDTO,
    OrganizationUpdateRequest,
    OrgMemberDTO,
    UpdateMemberRoleRequest,
)
from app.services.audit import create_notification, record_activity

router = APIRouter(prefix="/organizations", tags=["Organizations"])


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:90] or f"org-{uuid.uuid4().hex[:6]}"


@router.get("", response_model=ApiResponse[list[OrganizationDTO]], summary="List my organizations")
async def list_organizations(
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[list[OrganizationDTO]]:
    result = await db.execute(
        select(Organization, OrganizationMember.role)
        .join(OrganizationMember, OrganizationMember.organization_id == Organization.id)
        .where(OrganizationMember.user_id == current_user.id)
        .order_by(Organization.created_at.desc())
    )
    items = []
    for org, role in result.all():
        dto = OrganizationDTO.model_validate(org)
        dto.my_role = role
        items.append(dto)
    return ApiResponse(data=items)


@router.post(
    "",
    response_model=ApiResponse[OrganizationDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Create an organization (caller becomes owner)",
)
async def create_organization(
    payload: OrganizationCreateRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[OrganizationDTO]:
    slug = payload.slug or _slugify(payload.name)
    exists = (
        await db.execute(select(Organization.id).where(Organization.slug == slug))
    ).scalar_one_or_none()
    if exists is not None:
        raise ConflictError(
            f"Organization slug '{slug}' is already taken.", error_code="SLUG_EXISTS"
        )

    now = datetime.now(UTC)
    org = Organization(
        name=payload.name,
        slug=slug,
        description=payload.description,
        owner_id=current_user.id,
    )
    db.add(org)
    await db.flush()

    db.add(
        OrganizationMember(
            organization_id=org.id,
            user_id=current_user.id,
            role="owner",
            joined_at=now,
        )
    )
    await record_activity(
        db,
        organization_id=org.id,
        actor_id=current_user.id,
        entity_type="organization",
        entity_id=org.id,
        action="organization.created",
        metadata={"name": org.name, "slug": org.slug},
    )
    await db.commit()
    await db.refresh(org)

    dto = OrganizationDTO.model_validate(org)
    dto.my_role = "owner"
    return ApiResponse(data=dto)


@router.get(
    "/{org_id}",
    response_model=ApiResponse[OrganizationDTO],
    summary="Get organization details",
)
async def get_organization(
    org_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[OrganizationDTO]:
    membership = await get_org_membership(db, org_id, current_user.id)
    org = await db.get(Organization, org_id)
    if org is None:
        raise NotFoundError("Organization not found.", error_code="ORG_NOT_FOUND")
    dto = OrganizationDTO.model_validate(org)
    dto.my_role = membership.role
    return ApiResponse(data=dto)


@router.patch(
    "/{org_id}",
    response_model=ApiResponse[OrganizationDTO],
    summary="Update organization (owner/admin only)",
)
async def update_organization(
    org_id: uuid.UUID,
    payload: OrganizationUpdateRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[OrganizationDTO]:
    membership = await ensure_org_role(db, org_id, current_user.id, {"owner", "admin"})
    org = await db.get(Organization, org_id)
    if org is None:
        raise NotFoundError("Organization not found.", error_code="ORG_NOT_FOUND")

    if payload.name is not None:
        org.name = payload.name
    if payload.description is not None:
        org.description = payload.description

    await record_activity(
        db,
        organization_id=org.id,
        actor_id=current_user.id,
        entity_type="organization",
        entity_id=org.id,
        action="organization.updated",
        metadata={"name": org.name},
    )
    await db.commit()
    await db.refresh(org)
    dto = OrganizationDTO.model_validate(org)
    dto.my_role = membership.role
    return ApiResponse(data=dto)


@router.get(
    "/{org_id}/members",
    response_model=ApiResponse[list[OrgMemberDTO]],
    summary="List organization members",
)
async def list_members(
    org_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[list[OrgMemberDTO]]:
    await get_org_membership(db, org_id, current_user.id)
    result = await db.execute(
        select(OrganizationMember)
        .options(selectinload(OrganizationMember.user))
        .where(OrganizationMember.organization_id == org_id)
        .order_by(OrganizationMember.joined_at.asc())
    )
    members = [
        OrgMemberDTO(
            user_id=m.user_id,
            email=m.user.email,
            full_name=m.user.full_name,
            role=m.role,
            joined_at=m.joined_at,
        )
        for m in result.scalars().all()
    ]
    return ApiResponse(data=members)


@router.post(
    "/{org_id}/invitations",
    response_model=ApiResponse[InvitationDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Invite a user by email (owner/admin only)",
)
async def invite_member(
    org_id: uuid.UUID,
    payload: InviteMemberRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
    settings: SettingsDep,
) -> ApiResponse[InvitationDTO]:
    await ensure_org_role(db, org_id, current_user.id, {"owner", "admin"})
    email_normalized = payload.email.lower()

    existing_invite = await db.execute(
        select(Invitation.id).where(
            Invitation.organization_id == org_id,
            Invitation.email == email_normalized,
            Invitation.status == "pending",
        )
    )
    if existing_invite.scalar_one_or_none() is not None:
        raise ConflictError(
            "A pending invitation already exists for this email.",
            error_code="INVITE_ALREADY_PENDING",
        )

    raw_token = generate_opaque_token(32)
    now = datetime.now(UTC)
    invite = Invitation(
        organization_id=org_id,
        email=email_normalized,
        role=payload.role,
        token_hash=hash_token(raw_token),
        status="pending",
        invited_by_id=current_user.id,
        expires_at=now + timedelta(days=7),
        created_at=now,
    )
    db.add(invite)
    await db.flush()
    await record_activity(
        db,
        organization_id=org_id,
        actor_id=current_user.id,
        entity_type="invitation",
        entity_id=invite.id,
        action="member.invited",
        metadata={"email": email_normalized, "role": payload.role},
    )
    await db.commit()
    await db.refresh(invite)

    dto = InvitationDTO.model_validate(invite)
    if settings.environment in {"development", "test"}:
        dto.debug_invite_token = raw_token
    return ApiResponse(data=dto)


@router.post(
    "/invitations/{token}/accept",
    response_model=ApiResponse[dict[str, str]],
    summary="Accept an organization invitation",
)
async def accept_invitation(
    token: str,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[dict[str, str]]:
    result = await db.execute(select(Invitation).where(Invitation.token_hash == hash_token(token)))
    invite = result.scalar_one_or_none()
    if invite is None or invite.status != "pending":
        raise BadRequestError(
            "Invitation is invalid or already handled.", error_code="INVALID_INVITE"
        )
    if invite.expires_at < datetime.now(UTC):
        raise BadRequestError("Invitation has expired.", error_code="INVITE_EXPIRED")
    if invite.email != current_user.email.lower():
        raise ForbiddenError(
            "This invitation was sent to a different email address.",
            error_code="INVITE_EMAIL_MISMATCH",
        )

    existing_member = (
        await db.execute(
            select(OrganizationMember.id).where(
                OrganizationMember.organization_id == invite.organization_id,
                OrganizationMember.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if existing_member is None:
        db.add(
            OrganizationMember(
                organization_id=invite.organization_id,
                user_id=current_user.id,
                role=invite.role,
                joined_at=datetime.now(UTC),
            )
        )
    invite.status = "accepted"
    await record_activity(
        db,
        organization_id=invite.organization_id,
        actor_id=current_user.id,
        entity_type="organization_member",
        entity_id=current_user.id,
        action="member.joined",
        metadata={"role": invite.role},
    )
    await create_notification(
        db,
        user_id=current_user.id,
        organization_id=invite.organization_id,
        notification_type="org_joined",
        title="Welcome to the organization",
        message=f"You joined the organization as {invite.role}.",
    )
    await db.commit()
    return ApiResponse(
        data={"message": "Invitation accepted.", "organization_id": str(invite.organization_id)}
    )


@router.post(
    "/invitations/{token}/reject",
    response_model=ApiResponse[dict[str, str]],
    summary="Reject an organization invitation",
)
async def reject_invitation(
    token: str,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[dict[str, str]]:
    result = await db.execute(select(Invitation).where(Invitation.token_hash == hash_token(token)))
    invite = result.scalar_one_or_none()
    if invite is None or invite.status != "pending":
        raise BadRequestError(
            "Invitation is invalid or already handled.", error_code="INVALID_INVITE"
        )
    if invite.email != current_user.email.lower():
        raise ForbiddenError("Invitation email mismatch.", error_code="INVITE_EMAIL_MISMATCH")

    invite.status = "rejected"
    await db.commit()
    return ApiResponse(data={"message": "Invitation rejected."})


@router.patch(
    "/{org_id}/members/{member_user_id}",
    response_model=ApiResponse[dict[str, str]],
    summary="Update member role (owner/admin only)",
)
async def update_member_role(
    org_id: uuid.UUID,
    member_user_id: uuid.UUID,
    payload: UpdateMemberRoleRequest,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[dict[str, str]]:
    await ensure_org_role(db, org_id, current_user.id, {"owner", "admin"})
    result = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == member_user_id,
        )
    )
    member = result.scalar_one_or_none()
    if member is None:
        raise NotFoundError("Member not found.", error_code="MEMBER_NOT_FOUND")
    if member.role == "owner":
        raise BadRequestError(
            "Cannot change role of the organization owner.", error_code="OWNER_PROTECTED"
        )

    member.role = payload.role
    await record_activity(
        db,
        organization_id=org_id,
        actor_id=current_user.id,
        entity_type="organization_member",
        entity_id=member_user_id,
        action="member.role_updated",
        metadata={"role": payload.role},
    )
    await db.commit()
    return ApiResponse(data={"message": "Member role updated.", "role": member.role})


@router.delete(
    "/{org_id}/members/{member_user_id}",
    response_model=ApiResponse[dict[str, str]],
    summary="Remove a member from organization (owner/admin only)",
)
async def remove_member(
    org_id: uuid.UUID,
    member_user_id: uuid.UUID,
    db: DBSessionDep,
    current_user: CurrentUserDep,
) -> ApiResponse[dict[str, str]]:
    await ensure_org_role(db, org_id, current_user.id, {"owner", "admin"})
    result = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == member_user_id,
        )
    )
    member = result.scalar_one_or_none()
    if member is None:
        raise NotFoundError("Member not found.", error_code="MEMBER_NOT_FOUND")
    if member.role == "owner":
        raise BadRequestError("Cannot remove the organization owner.", error_code="OWNER_PROTECTED")

    await db.delete(member)
    await record_activity(
        db,
        organization_id=org_id,
        actor_id=current_user.id,
        entity_type="organization_member",
        entity_id=member_user_id,
        action="member.removed",
    )
    await db.commit()
    return ApiResponse(data={"message": "Member removed."})
