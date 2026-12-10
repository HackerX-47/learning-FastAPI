# Authentication - Registration and Login with JWT

# A JWT (JSON Web Token) consists of 3 parts separated by dots (`.`):

# `HEADER.PAYLOAD.SIGNATURE`

# 1. HEADER
# - Contains the token type and signing algorithm.
# - Example:
# ```json
# {
#   "alg": "HS256",
#   "typ": "JWT"
# }
# ```

# 2. PAYLOAD
# - Contains claims (information about the user and token).
# - Example:
# ```json
# {
#   "sub": "12",
#   "username": "buddy",
#   "exp": 1790000000
# }
# ```
# - `sub` → Subject (user ID)
# - `username` → Username
# - `exp` → Expiration time (Unix timestamp)

# 3. SIGNATURE
# - Used to verify that the token hasn't been tampered with and was signed using the correct secret key.
# - Generated using:
# ```python
# signature = HMACSHA256(
#     base64UrlEncode(header) + "." + base64UrlEncode(payload),
#     SECRET_KEY
# )
# ```

# IMPORTANT:
# - Header and payload are Base64URL-encoded, NOT encrypted.
# - Anyone who has the token can decode and read its payload.
# - The signature ensures integrity and authenticity.
# - Never store passwords or sensitive information in the JWT payload.


from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from starlette.exceptions import HTTPException as StarletteHTTPException

from contextlib import asynccontextmanager
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from routers import posts, users

import models
from database import Base, engine, get_db


@asynccontextmanager           
async def lifespan(_app: FastAPI):
    # Startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    await engine.dispose()

app = FastAPI(lifespan=lifespan)      


# ── STATIC / MEDIA / TEMPLATES ────────────────

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/media", StaticFiles(directory="media"), name="media")

templates = Jinja2Templates(directory="templates")

app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(posts.router, prefix="/api/posts", tags=["posts"])
# tags is metadata used by FastAPI to organize and group API endpoints in the automatically generated API documentation (Swagger UI).

# ── HTML ROUTES ───────────────────────────────

# GET /  (HOME)
# GET /posts
@app.get("/", name="home")
@app.get("/posts", name="posts")
async def home(
    request: Request, 
    db: Annotated[AsyncSession, Depends(get_db)]
):

    result = await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.author))
        .order_by(models.Post.date_posted.desc()),
    )
    posts = result.scalars().all()
    return templates.TemplateResponse(
        request,
        "home.html",
        {"posts": posts, "title": "Home"},
    )
# selectinload(models.Post.author) → loads every post's author up front, so the template can use post.author.username safely


# GET POST PAGE
@app.get("/posts/{post_id}")
async def post_page(
    request: Request, 
    post_id: int, 
    db: Annotated[AsyncSession, Depends(get_db)]
):

    result = await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.author),)
        .where(models.Post.id == post_id)
    )
    post = result.scalars().first()
    if post:
        title = post.title[:50]
        return templates.TemplateResponse(
            request,
            "post.html",
            {"post": post, "title": title},
        )
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, 
        detail="Post not found"
    )  
# /posts/999 → 404 HTML error page ("Post not found") | /posts/abc → 422 HTML error page


# GET specific user post's
@app.get("/users/{user_id}/posts", name="user_posts")
async def user_posts_page(
    request: Request,
    user_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
):

    # Find user
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Then find all the posts written by the user
    result = await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.author))
        .where(models.Post.user_id == user_id)
        .order_by(models.Post.date_posted.desc()),
    )
    posts = result.scalars().all()
    return templates.TemplateResponse(
        request,
        "user_posts.html",
        {"posts": posts, "user": user, "title": f"{user.username}'s Posts"},
    )
# two queries: the user first (so a missing user gives a clean 404), then that user's posts

# login & register routes
@app.get("/login", include_in_schema=False)
async def login_page(request: Request):
    return templates.TemplateResponse(
        request,
        "login.html",
        {"title": "Login"},
    )


@app.get("/register", include_in_schema=False)
async def register_page(request: Request):
    return templates.TemplateResponse(
        request,
        "register.html",
        {"title": "Register"},
    )


# ── EXCEPTION HANDLERS ────────────────────────

# It returns a JSON error for API routes and an HTML error page for normal website routes.
@app.exception_handler(StarletteHTTPException)
async def general_http_exception_handler(
    request: Request, 
    exception: StarletteHTTPException
):

    if request.url.path.startswith("/api"):
        return await http_exception_handler(request, exception)
    
    message = (
        exception.detail
        if exception.detail
        else "An error occurred. Please check your request and try again."
    )

    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": exception.status_code,
            "title": exception.status_code,
            "message": message,
        },
        status_code=exception.status_code,
    )


# handles invalid input sent by the client when it fails FastAPI's request validation.
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, 
    exception: RequestValidationError
):
    
    if request.url.path.startswith("/api"):
        return await request_validation_exception_handler(request, exception)
    
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "title": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "message": "Invalid request. Please check your input and try again.",
        },
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )