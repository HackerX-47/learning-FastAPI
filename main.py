# ─────────────────────────────────────────────
#  FASTAPI — ASYNC CODE WITH SQLALCHEMY (VIDEO 7)
# ─────────────────────────────────────────────

# Converting to Async Code  (Video-7)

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
# These are default JSON-producing handlers that you can reuse inside your custom 
# exception-handling logic instead of manually constructing JSON responses every time.


import models
from database import Base, engine, get_db
from schemas import (
    PostCreate,
    PostResponse,
    PostUpdate,
    UserCreate,
    UserResponse,
    UserUpdate,
)

# what's new in the imports (vs the sync version):
#   AsyncSession        → the async version of a DB session — its I/O methods must be awaited
#   select              → SQLAlchemy 2.0-style query builder: select(models.Post).where(...)
#   selectinload        → eager-loads a relationship as part of the query (see lazy loading below)
#   asynccontextmanager → turns an async generator into an async context manager (used for lifespan)
#   http_exception_handler / request_validation_exception_handler → FastAPI's default handlers, reused below


# ── LAZY LOADING vs ASYNC ─────────────────────

# In SQLAlchemy, Lazy Loading is a technique where related database objects are fetched only when you actually access them, rather than loading everything immediately.
# Traditional lazy loading is problematic with AsyncSession
# Lazy loading isn't entirely unsupported in async SQLAlchemy. Implicit I/O through ordinary attribute access is the problem.
#   → post.author on a post whose author wasn't loaded raises an error instead of quietly loading it (StatementError in my test)

# How do we solve:
# Method 1: Eager Loading with selectinload()
# Instead of waiting until you access user.posts, tell SQLAlchemy to fetch the related posts as part of your query.
#   → .options(selectinload(models.Post.author))   ← used in most queries below
# Method 2: Use AsyncAttrs
# SQLAlchemy provides AsyncAttrs, which allows you to explicitly await lazy-loaded attributes.
#   → author = await post.awaitable_attrs.author   (the Base class must inherit AsyncAttrs)
# Method 3: Explicitly query the relationship
#   → select the related rows yourself with a second query (user_posts_page below does this: it queries Post by user_id)



# ── LIFESPAN (STARTUP / SHUTDOWN) ─────────────

# (Async way of creating data tables, iff doesn't exist)
# Lifespan manages operations that should happen when your FastAPI application starts and shuts down.
# code before `yield` runs once at startup, code after `yield` runs once at shutdown
# create_all only creates MISSING tables — it never alters a table that already exists
@asynccontextmanager            # turns it into async context manager 
async def lifespan(_app: FastAPI):
    # Startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    await engine.dispose()
# conn.run_sync(...) → runs a normal (sync) SQLAlchemy function, here create_all, through the async connection
# engine.dispose() → closes the engine's pooled connections on shutdown

app = FastAPI(lifespan=lifespan)       # hand the lifespan function to the app


# ── STATIC / MEDIA / TEMPLATES ────────────────

# /static → CSS, JS, images that belong to the site | /media → files uploaded by users (e.g. profile pictures)
# both folders must exist when the app starts
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/media", StaticFiles(directory="media"), name="media")


templates = Jinja2Templates(directory="templates")



# ── HTML ROUTES ───────────────────────────────

# async query pattern used in every route below:
#   result = await db.execute(select(...))   → runs the query (awaited — it's I/O)
#   result.scalars().all()                   → list of model objects
#   result.scalars().first()                 → first object, or None if nothing matched
# db: Annotated[AsyncSession, Depends(get_db)] → FastAPI calls get_db() for each request and passes the session in
# routes are `async def` because they await the database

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
        .options(selectinload(models.Post.author),)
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
        .where(models.Post.user_id == user_id),
    )
    posts = result.scalars().all()
    return templates.TemplateResponse(
        request,
        "user_posts.html",
        {"posts": posts, "user": user, "title": f"{user.username}'s Posts"},
    )
# two queries: the user first (so a missing user gives a clean 404), then that user's posts


# ── USERS API ─────────────────────────────────

# CREATE a new user
@app.post(
    "/api/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    user: UserCreate, 
    db: Annotated[AsyncSession, Depends(get_db)]
):

    # SEARCH for a user with same name
    result = await db.execute(select(models.User).where(models.User.username == user.username),)
    existing_user = result.scalars().first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists",
        )

    # Also for user with same email
    result = await db.execute(select(models.User).where(models.User.email == user.email),)
    existing_email = result.scalars().first()

    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # IF NOT, CREATE new
    new_user = models.User(
        username=user.username,
        email=user.email,
    )

    db.add(new_user)    # it isn't a IO function.
    await db.commit()
    await db.refresh(new_user)

    return new_user
# db.add(...)      → NOT awaited: only stages the object in the session, no database I/O yet
# await db.commit()  → actually writes it to the database
# await db.refresh(new_user) → reloads the row from the database so DB-generated values (e.g. id) are filled in
# → 201 {"username": "omkar", "email": "o@x.com", "id": 1, "image_file": null}
# duplicate username → 400 {"detail": "Username already exists"} | duplicate email → 400 {"detail": "Email already registered"}


# GET user
@app.get(
    "/api/users/{user_id}", 
    response_model=UserResponse
)
async def get_user(
    user_id: int, 
    db: Annotated[AsyncSession, Depends(get_db)]
):

    # SEARCH in the users table
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if user:
        return user
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, 
        detail="User not found"
    )


# GET each user posts
@app.get(
    "/api/users/{user_id}/posts", 
    response_model=list[PostResponse]
)
async def get_user_posts(
    user_id: int, 
    db: Annotated[AsyncSession, Depends(get_db)]
):

    # FIND user
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # FIND all his posts
    result = await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.author))
        .where(models.Post.user_id == user_id),
    )
    posts = result.scalars().all()

    return posts
# selectinload is needed here too — PostResponse includes the author, so it must already be loaded when the response is built


# UPDATE each user
@app.patch("/api/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user_update: UserUpdate,   
    db: Annotated[AsyncSession, Depends(get_db)],
):

    # SEARCH user
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # UPDATE username
    # only checks for a clash when a new username was sent AND it differs from the current one
    if user_update.username is not None and user_update.username != user.username:

        # SEARCH whether the new one doesn't already exists
        result = await db.execute(select(models.User).where(models.User.username == user_update.username),)
        existing_user = result.scalars().first()

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists",
            )

    # same check for the email
    if user_update.email is not None and user_update.email != user.email:

        # SEARCH whether the new email doesn't already exists
        result = await db.execute(select(models.User).where(models.User.email == user_update.email),)
        existing_email = result.scalars().first()

        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

    # CHANGE 
    # PATCH = partial update → only fields that were actually sent (not None) are changed
    if user_update.username is not None:
        user.username = user_update.username
    if user_update.email is not None:
        user.email = user_update.email
    if user_update.image_file is not None:
        user.image_file = user_update.image_file

    await db.commit()
    await db.refresh(user)

    return user
# PATCH {"email": "new@x.com"} → 200, only the email changes


# DELETE user
@app.delete(
    "/api/users/{user_id}", 
    status_code=status.HTTP_204_NO_CONTENT
)
async def delete_user(
    user_id: int, 
    db: Annotated[AsyncSession, Depends(get_db)]
):
    
    # SEARCH whether it exists
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    await db.delete(user)
    await db.commit()
# unlike db.add(), db.delete() IS awaited in AsyncSession — it can need I/O (e.g. loading related rows for cascade deletes)
# 204 No Content → success with an EMPTY body (nothing is returned)


# ── POSTS API ─────────────────────────────────

# GET all posts JSON
@app.get("/api/posts", response_model=list[PostResponse])
async def get_posts(db: Annotated[AsyncSession, Depends(get_db)]):

    result = await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.author)),
    )
    posts = result.scalars().all()
    return posts


# CREATE a new post
@app.post(
    "/api/posts",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_post(
    post: PostCreate, 
    db: Annotated[AsyncSession, Depends(get_db)]
):

    # SEARCH for the user
    result = await db.execute(select(models.User).where(models.User.id == post.user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # NEW POST contents
    new_post = models.Post(
        title=post.title,
        content=post.content,
        user_id=post.user_id,
    )

    db.add(new_post)
    await db.commit()
    await db.refresh(new_post, attribute_names=["author"])

    return new_post
# refresh(new_post, attribute_names=["author"]) → loads the author relationship on the brand-new post
#   needed because PostResponse includes author — without it, new_post.author raises an error (lazy load in async)
# unknown user_id → 404 {"detail": "User not found"}


# GET a post
@app.get(
    "/api/posts/{post_id}", 
    response_model=PostResponse
)
async def get_post(
    post_id: int, 
    db: Annotated[AsyncSession, Depends(get_db)]
):

    # SEARCH post
    result = await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.author))
        .where(models.Post.id == post_id),
    )
    post = result.scalars().first()

    if post:
        return post
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, 
        detail="Post not found"
    )


# EDIT whole post
# PUT = replace the whole post → the body is a full PostCreate (title, content, user_id all required)
@app.put("/api/posts/{post_id}", response_model=PostResponse)
async def update_post_full(
    post_id: int,
    post_data: PostCreate,              # new data
    db: Annotated[AsyncSession, Depends(get_db)],
):

    # SEARCH for the post
    result = await db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Post not found"
        )

    # if the post is being moved to a different user_id, make sure that user actually exists
    if post_data.user_id != post.user_id:
        result = await db.execute(select(models.User).where(models.User.id == post_data.user_id))
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

    # CHANGE
    post.title = post_data.title
    post.content = post_data.content
    post.user_id = post_data.user_id

    await db.commit()
    await db.refresh(post, attribute_names=["author"])

    return post
# refresh(..., attribute_names=["author"]) → loads the (possibly new) author so the response can include it


# EDIT some part of the post
# PATCH = partial update → the body is a PostUpdate (every field optional)
@app.patch("/api/posts/{post_id}", response_model=PostResponse)
async def update_post_partial(
    post_id: int,
    post_data: PostUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
):

    # SEARCH the post
    result = await db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Post not found"
        )

    # This code updates only the fields the user actually provided, without changing the other fields of the existing post.
    update_data = post_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(post, field, value)

    await db.commit()
    await db.refresh(post, attribute_names=["author"])
    return post
# model_dump(exclude_unset=True) → only fields the client actually SENT
#   PostUpdate()            → {}
#   PostUpdate(title="x")   → {'title': 'x'}
#   PostUpdate(title=None)  → {'title': None}   (a field sent as null still counts as sent)
# setattr(post, field, value) → sets the attribute whose name is in `field`, e.g. post.title = "x"
# PATCH {"title": "Edited"} → only the title changes, content stays as it was


# DELETE post
@app.delete(
    "/api/posts/{post_id}", 
    status_code=status.HTTP_204_NO_CONTENT
)
async def delete_post(
    post_id: int, 
    db: Annotated[AsyncSession, Depends(get_db)]
):

    # SEARCH post
    result = await db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Post not found"
        )

    await db.delete(post)
    await db.commit()


# ── EXCEPTION HANDLERS ────────────────────────

# EXCEPTION HANDLER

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
# /api/... → FastAPI's default JSON handler is reused (no hand-built JSONResponse any more)
# everything else → HTML error page, sent with the real status code
# /api/posts/999 → 404 {"detail": "Post not found"}   | /api/nope → 404 {"detail": "Not Found"}
# /posts/999     → 404 HTML error page                | /nope     → 404 HTML error page ("Not Found")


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
# /api/... → default 422 JSON {"detail": [ {...what failed and where...} ]}
# /posts/abc → 422 HTML error page ("Invalid request. Please check your input and try again.")