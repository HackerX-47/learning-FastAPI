# ──────────────────────────────────────────────────
#  FASTAPI — POST REQUESTS + REQUEST/RESPONSE MODELS
# ──────────────────────────────────────────────────

from fastapi import FastAPI, Request, HTTPException, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as Starlette_HTTP_Exception

from data import posts
from schemas import PostCreate, PostResponse     # NEW — Pydantic models from schemas.py
# PostCreate   → shape of the data the CLIENT sends (request body)
# PostResponse → shape of the data the API SENDS BACK (response)


# ── APP / TEMPLATES / STATIC (same as before) ─

app =FastAPI()
templates = Jinja2Templates(directory="templates")

app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static",
)


# ── HTML ROUTES (same as before) ──────────────

@app.get("/", name = "home")
@app.get("/posts", name = "posts")
def home(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={
            "posts" : posts,
            "title" : " Home",
        },
    )


@app.get("/posts/{post_id}")
def post_page(post_id: int, request: Request):
    for post in posts:
        if post.get("id") == post_id:
            title = post["title"][:50]

            return templates.TemplateResponse(
                request=request,
                name="post.html",
                context={
                    "post": post,
                    "title": title,
                },
            )

    raise HTTPException(
        status_code=404,
        detail="Post not found",
    )


# ── RESPONSE_MODEL ON GET ROUTES ──────────────

@app.get(
    "/api/posts",
    name = "JSON",
    response_model = list[PostResponse]      # NEW — a LIST of PostResponse objects
)
def get_posts():
    return posts                             # still returns plain dicts — FastAPI validates + converts them through PostResponse

@app.get(
    "/api/posts/{post_id}",
    name = "post_json",
    response_model = PostResponse            # NEW — a single PostResponse
)
def get_post(post_id: int):

    for post in posts:
        if post.get("id")   == post_id:
            return post
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
# response_model → filters the output: keys NOT declared in PostResponse are dropped (an extra "secret_internal" key in a post never reaches the client)
#                → also documents the response shape in /docs


# ── CREATE POST (POST REQUEST) ────────────────

## Create Post
@app.post(                                   # NEW — POST = client sends data to create something
    "/api/posts",                            # same URL as the GET list route — different HTTP method, so no clash
    name = "create_post",
    response_model = PostResponse,           # shape of what is sent back
    status_code = status.HTTP_201_CREATED,   # 201 Created instead of the default 200
)
def create_post(post: PostCreate):           # parameter typed with a Pydantic model → FastAPI reads the JSON request BODY and validates it
    new_id = max(p["id"] for p in posts) + 1 if posts else 1     # next id = highest existing id + 1 (1 if the list is empty)
    new_post = {
        "id": new_id,                        # id and date_posted aren't in PostCreate → the server decides them, not the client
        "author": post.author,               # validated data is accessed as attributes: post.author (not post["author"])
        "title": post.title,
        "content": post.content,
        "date_posted": "April 23, 2025",     # hardcoded → EVERY new post gets this same date
    }
    posts.append(new_post)                   # in-memory list only → new posts are lost when the server restarts (fastapi dev also restarts on every file save)
    return new_post                          # goes through response_model → 201 + JSON body
# POST valid body      → 201 {"title": ..., "content": ..., "author": ..., "id": 3, "date_posted": "April 23, 2025"}
# POST missing field   → 422 {"detail": [{"type": "missing", "loc": ["body", "content"], "msg": "Field required", ...}]}
# POST wrong type      → 422 {"detail": [{"type": "string_type", "loc": ["body", "title"], "msg": "Input should be a valid string", ...}]}
# POST invalid JSON    → 422 {"detail": [{"type": "json_invalid", ...}]}
# keys the client sends that PostCreate doesn't declare (e.g. "id": 999) are ignored — the server-generated id is used
# invalid body → RequestValidationError → handled by the handler below (JSON, because the path starts with /api)
# test POST from /docs (Swagger UI → "Try it out") — the browser address bar can only send GET


# ── EXCEPTION HANDLERS (same as before) ───────

## StarletteHTTPException Handler
@app.exception_handler(Starlette_HTTP_Exception)
def general_http_exception_handler(request: Request, exception: Starlette_HTTP_Exception):
    message = (
        exception.detail
        if exception.detail
        else "An error occurred. Please check your request and try again."
    )

    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=exception.status_code,
            content={"detail": message},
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


### RequestValidationError Handler
@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exception: RequestValidationError):
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exception.errors()},
        )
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