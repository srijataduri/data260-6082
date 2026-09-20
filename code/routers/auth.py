"""Authentication routes for DATA 260 HW3."""

from __future__ import annotations

import time
from pathlib import Path

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.status import HTTP_302_FOUND, HTTP_401_UNAUTHORIZED


router = APIRouter()

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

VALID_USERNAME = "admin"
VALID_PASSWORD = "password"

# A session becomes inactive after two minutes without activity.
IDLE_TIMEOUT_SECONDS = 120


def active_user(request: Request) -> str | None:
    """Return the logged-in user unless the session has expired."""

    user = request.session.get("user")
    last_activity = request.session.get("last_activity")

    if not user or last_activity is None:
        return None

    current_time = time.time()

    if current_time - float(last_activity) > IDLE_TIMEOUT_SECONDS:
        request.session.clear()
        return None

    request.session["last_activity"] = current_time
    return str(user)


@router.get("/")
def home(request: Request):
    """Display the municipal transit application home page."""

    user = active_user(request)

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"user": user},
    )


@router.get("/login")
def login_page(request: Request):
    """Display the login form."""

    user = active_user(request)

    if user:
        return RedirectResponse(
            url="/dashboard",
            status_code=HTTP_302_FOUND,
        )

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "user": None,
            "error": None,
        },
    )


@router.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    """Validate credentials and create a logged-in session."""

    if username == VALID_USERNAME and password == VALID_PASSWORD:
        request.session.clear()
        request.session["user"] = username
        request.session["last_activity"] = time.time()

        return RedirectResponse(
            url="/dashboard",
            status_code=HTTP_302_FOUND,
        )

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "user": None,
            "error": "Invalid username or password.",
        },
        status_code=HTTP_401_UNAUTHORIZED,
    )

@router.get("/dashboard")
def dashboard(request: Request):
    """Display the protected dashboard for a logged-in user."""

    user = active_user(request)

    if not user:
        return RedirectResponse(
            url="/login?expired=1",
            status_code=HTTP_302_FOUND,
        )

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"user": user},
    )


@router.get("/logout")
def logout(request: Request):
    """Clear the session and return to the home page."""

    request.session.clear()

    return RedirectResponse(
        url="/",
        status_code=HTTP_302_FOUND,
    )