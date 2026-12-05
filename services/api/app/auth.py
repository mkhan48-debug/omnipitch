from __future__ import annotations

from dataclasses import dataclass

from fastapi import Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from .errors import ApiError
from .models import Membership, Role, User
from .settings import get_settings


@dataclass(frozen=True, slots=True)
class Principal:
    subject: str


@dataclass(frozen=True, slots=True)
class AccessContext:
    user_id: str
    subject: str
    workspace_id: str
    role: Role


def current_principal(
    authorization: str | None = Header(default=None),
    x_omnipitch_subject: str | None = Header(default=None),
) -> Principal:
    """Resolve the authenticated subject from a trusted identity boundary.

    Production deployments terminate OIDC at an auth proxy and pass a verified
    ``X-OmniPitch-Subject`` header.  Development has one explicit local subject;
    arbitrary bearer tokens are never decoded as if they were verified JWTs.
    """

    settings = get_settings()
    if x_omnipitch_subject and settings.trusted_auth_proxy:
        return Principal(x_omnipitch_subject.strip())
    if settings.environment in {"development", "test"}:
        if authorization and authorization.startswith("Bearer dev-"):
            return Principal(authorization.removeprefix("Bearer ").strip())
        return Principal("dev-owner")
    raise ApiError(401, "authentication_required", "A verified OIDC session is required.")


def authorize_workspace(
    db: Session,
    principal: Principal,
    workspace_id: str,
    allowed_roles: set[Role] | None = None,
) -> AccessContext:
    row = db.execute(
        select(User, Membership)
        .join(Membership, Membership.user_id == User.id)
        .where(
            User.subject == principal.subject,
            User.disabled.is_(False),
            Membership.workspace_id == workspace_id,
        )
    ).first()
    if not row:
        # Do not disclose whether the workspace exists.
        raise ApiError(404, "resource_not_found", "The requested resource was not found.")
    user, membership = row
    if allowed_roles and membership.role not in allowed_roles:
        raise ApiError(403, "insufficient_role", "Your workspace role cannot perform this action.")
    return AccessContext(user.id, user.subject, workspace_id, membership.role)


READ_ROLES = {Role.OWNER, Role.ADMIN, Role.ANALYST, Role.COACH, Role.PLAYER, Role.VIEWER}
ANALYZE_ROLES = {Role.OWNER, Role.ADMIN, Role.ANALYST, Role.COACH}
COACH_ROLES = {Role.OWNER, Role.ADMIN, Role.ANALYST, Role.COACH}
ADMIN_ROLES = {Role.OWNER, Role.ADMIN}
