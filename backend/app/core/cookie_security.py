import os

from pathlib import Path
from dotenv import load_dotenv
from urllib.parse import urlsplit

from fastapi import Request, Response, HTTPException


# LOAD ENVIRONMENT VARIABLES

load_dotenv(
    Path(__file__).resolve().parents[2] / ".env"
)


APP_ENV = os.getenv(
    "APP_ENV",
    "production"
)

APP_ORIGIN = os.getenv(
    "APP_ORIGIN",
    ""
)

COOKIE_SECURE = (
    os.getenv("COOKIE_SECURE", "true").lower() == "true"
)

COOKIE_NAME = "refresh_token"

COOKIE_PATH = "/api/v1/auth"

COOKIE_MAX_AGE = 7 * 24 * 60 * 60


# VALIDATE CONFIGURATION

if not APP_ORIGIN:

    raise RuntimeError("APP_ORIGIN is missing")


if APP_ENV != "development":

    if not COOKIE_SECURE:

        raise RuntimeError(
            "Secure cookies are required in production"
        )

    if urlsplit(APP_ORIGIN).scheme != "https":

        raise RuntimeError(
            "HTTPS origin is required in production"
        )


# CSRF PROTECTION

def verify_request_origin(request: Request):

    origin = request.headers.get("origin")

    if origin != APP_ORIGIN:

        raise HTTPException(
            status_code=403,
            detail="Request origin not allowed"
        )


# SET REFRESH TOKEN COOKIE

def set_refresh_cookie(
    response: Response,
    refresh_token: str
):

    response.set_cookie(

        key=COOKIE_NAME,

        value=refresh_token,

        httponly=True,

        secure=COOKIE_SECURE,

        samesite="strict",

        max_age=COOKIE_MAX_AGE,

        path=COOKIE_PATH
    )


# GET REFRESH TOKEN COOKIE

def get_refresh_cookie(
    request: Request
) -> str:

    refresh_token = request.cookies.get(
        COOKIE_NAME
    )

    if not refresh_token or len(refresh_token) != 43:

        raise HTTPException(
            status_code=401,
            detail="Missing or invalid refresh token"
        )

    return refresh_token


# DELETE REFRESH TOKEN COOKIE

def delete_refresh_cookie(
    response: Response
):

    response.delete_cookie(

        key=COOKIE_NAME,

        path=COOKIE_PATH,

        httponly=True,

        secure=COOKIE_SECURE,

        samesite="strict"
    )