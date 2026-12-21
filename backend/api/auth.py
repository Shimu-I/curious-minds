from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from backend import auth
from backend.documents.errors import PaperError

router = APIRouter(prefix="/auth", tags=["sign in"])


class Login(BaseModel):
    password: str = Field(max_length=200)


def _client(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.get("/status", summary="Is a password set, and are you signed in?")
def status(request: Request):
    return {
        "enabled": auth.is_enabled(),
        "signed_in": auth.token_is_valid(request.cookies.get(auth.COOKIE)),
    }


@router.post("/login", summary="Sign in")
def login(payload: Login, request: Request, response: Response):
    if not auth.is_enabled():
        return {"enabled": False, "signed_in": True}
    client = _client(request)
    if auth.locked(client):
        raise PaperError(
            "too_many_attempts", "Too many wrong passwords. Wait a minute and try again.", 429
        )
    if not auth.verify(payload.password):
        auth.record_failure(client)
        raise PaperError("wrong_password", "That password is not right.", 401)
    auth.clear_failures(client)
    secure = (
        request.url.scheme == "https"
        or request.headers.get("x-forwarded-proto", "").lower() == "https"
    )
    response.set_cookie(
        auth.COOKIE,
        auth.make_token(),
        max_age=auth.SESSION_SECONDS,
        httponly=True,
        samesite="lax",
        secure=secure,
    )
    return {"enabled": True, "signed_in": True}


@router.post("/logout", summary="Sign out")
def logout(response: Response):
    response.delete_cookie(auth.COOKIE)
    return {"signed_in": False}
