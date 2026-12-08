"""Sign-in: a token for a username and a password."""

from fastapi import APIRouter, HTTPException, status

from crawler.api import schemas
from crawler.api.auth import authenticate, create_token
from crawler.api.routers.deps import AppSettings, Viewer

router = APIRouter(prefix="/auth", tags=["sign-in"])


@router.post(
    "/login",
    response_model=schemas.LoginResponse,
    responses={401: {"description": "Wrong username or password."}},
)
def login(body: schemas.LoginRequest, settings: AppSettings) -> schemas.LoginResponse:
    """Exchange a username and a password for a token. Public.

    Send the token with every other request:
    `Authorization: Bearer <token>`. It is valid for eight hours.
    """
    identity = authenticate(body.username, body.password, settings)
    if identity is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "wrong username or password")
    token, expires = create_token(identity, settings)
    return schemas.LoginResponse(
        access_token=token, expires_at=expires, username=identity.username, role=identity.role
    )


@router.get("/me", response_model=schemas.Me)
def me(identity: Viewer) -> schemas.Me:
    """Who the token belongs to."""
    return schemas.Me(username=identity.username, role=identity.role)
