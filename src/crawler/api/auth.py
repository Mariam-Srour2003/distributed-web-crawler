"""Accounts, passwords and tokens (architecture, section 10).

- Two roles: `admin` and `viewer`. An admin can do everything a viewer
  can.
- Passwords are stored as bcrypt hashes only.
- A login returns a signed token (JWT, HS256) that is valid for eight
  hours. There is no refresh token: after eight hours the user signs in
  again.
"""

import hashlib
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.settings import Settings, get_settings

logger = logging.getLogger("crawler.api.auth")

ALGORITHM = "HS256"
TOKEN_HOURS = 8
ROLES = ("admin", "viewer")
# bcrypt reads at most 72 bytes of a password.
MAX_PASSWORD_BYTES = 72

bearer = HTTPBearer(auto_error=False, description="The token returned by POST /auth/login.")


@dataclass(frozen=True)
class Identity:
    username: str
    role: str


class TokenError(Exception):
    """The token is missing, malformed, wrongly signed or expired."""


def hash_password(password: str) -> str:
    encoded = password.encode("utf-8")
    if not encoded or len(encoded) > MAX_PASSWORD_BYTES:
        raise ValueError(f"a password must have 1 to {MAX_PASSWORD_BYTES} bytes")
    return bcrypt.hashpw(encoded, bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    encoded = password.encode("utf-8")
    if not encoded or len(encoded) > MAX_PASSWORD_BYTES:
        return False
    try:
        return bcrypt.checkpw(encoded, password_hash.encode("ascii"))
    except ValueError:
        return False


def _key(settings: Settings) -> bytes:
    """The signing key: always 32 bytes, whatever the length of the secret."""
    return hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()


def create_token(
    identity: Identity, settings: Settings, *, now: datetime | None = None
) -> tuple[str, datetime]:
    """A signed token for this user, and the moment it stops being valid."""
    issued = now or datetime.now(UTC)
    expires = issued + timedelta(hours=TOKEN_HOURS)
    claims = {"sub": identity.username, "role": identity.role, "iat": issued, "exp": expires}
    return jwt.encode(claims, _key(settings), algorithm=ALGORITHM), expires


def read_token(token: str, settings: Settings) -> Identity:
    try:
        claims = jwt.decode(
            token,
            _key(settings),
            algorithms=[ALGORITHM],
            options={"require": ["sub", "role", "exp"]},
        )
    except jwt.PyJWTError as error:
        raise TokenError(str(error)) from error
    if claims["role"] not in ROLES:
        raise TokenError("unknown role")
    return Identity(username=claims["sub"], role=claims["role"])


def ensure_accounts(settings: Settings) -> None:
    """Create the admin and the viewer account of the environment.

    Safe to repeat. An account that exists gets the password and the role
    of the environment again, so that changing `.env` is enough to
    change a password.
    """
    wanted = [
        (settings.admin_username, settings.admin_password, "admin"),
        (settings.viewer_username, settings.viewer_password, "viewer"),
    ]
    with session_scope() as session:
        for username, password, role in wanted:
            known = session.scalar(select(m.User).where(m.User.username == username))
            if known is None:
                session.execute(
                    insert(m.User)
                    .values(username=username, password_hash=hash_password(password), role=role)
                    .on_conflict_do_nothing(index_elements=["username"])
                )
            elif known.role != role or not verify_password(password, known.password_hash):
                known.role = role
                known.password_hash = hash_password(password)


def authenticate(username: str, password: str, settings: Settings) -> Identity | None:
    """The identity behind a username and a password, if they are right."""

    def lookup() -> m.User | None:
        with session_scope() as session:
            return session.scalar(select(m.User).where(m.User.username == username))

    user = lookup()
    if user is None and username in (settings.admin_username, settings.viewer_username):
        # The API started before the database was ready.
        ensure_accounts(settings)
        user = lookup()
    if user is None:
        # Spend the time of a real check, so that the answer does not
        # tell whether the username exists.
        verify_password(password, _DUMMY_HASH)
        return None
    if not verify_password(password, user.password_hash):
        return None
    return Identity(username=user.username, role=user.role)


_DUMMY_HASH = hash_password("not-a-real-account")


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),  # noqa: B008
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> Identity:
    """Any signed-in user. 401 without a valid token."""
    if credentials is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "sign in first: POST /auth/login",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return read_token(credentials.credentials, settings)
    except TokenError as error:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "the token is not valid or has expired",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error


def admin_user(identity: Identity = Depends(current_user)) -> Identity:  # noqa: B008
    """An administrator. 403 for a viewer."""
    if identity.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "this action needs the admin role")
    return identity
