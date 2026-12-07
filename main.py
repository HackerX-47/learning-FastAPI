# ───────────────────────────────────────────────────────────────
#  FASTAPI — PATH PARAMETERS, VALIDATION, ERROR HANDLING (PART 3)
# ───────────────────────────────────────────────────────────────

from fastapi import (
    FastAPI,          # creates the FastAPI application
    Request,          # represents the incoming HTTP request
    HTTPException,    # raises an HTTP error, such as 404 Not Found
    status,           # provides named constants for HTTP status codes
)
from fastapi.exceptions import RequestValidationError    # handles errors caused by invalid request data
from fastapi.responses import JSONResponse                # returns a response in JSON format
from fastapi.templating import Jinja2Templates            # loads and renders HTML templates using Jinja2
from fastapi.staticfiles import StaticFiles               # serves static files such as CSS, JavaScript, and images
from starlette.exceptions import HTTPException as Starlette_HTTP_Exception
# ↑ Starlette's HTTP exception class under an alias to distinguish it from FastAPI's HTTPException
from data import posts                                    # imports the posts variable from data.py


# ── APP / TEMPLATES / STATIC FILES ────────────

app = FastAPI()
templates = Jinja2Templates(directory="templates")    # folder is relative to where you LAUNCH the server (cwd), not to main.py

app.mount(
    "/static",                           # URL prefix → /static/...
    StaticFiles(directory="static"),     # folder must exist at startup, else RuntimeError: Directory 'static' does not exist
    name="static",                       # name lets templates build the URL with url_for('static', path=...)
)


# ── HTML ROUTES ───────────────────────────────

@app.get("/", name = "home")             # name= → used to reference the route (e.g. url_for('home') in a template)
@app.get("/posts", name = "posts")       # stacked decorators → one function, two URLs
def home(request: Request):              # TemplateResponse needs the request object

    return templates.TemplateResponse(
        request=request,
        name="home.html",                # file inside templates/
        context={                        # variables available inside the template: {{ posts }}, {{ title }}
            "posts" : posts,
            "title" : "Home",
        },
    )

@app.get("/posts/{post_id}")             # {post_id} = path parameter → passed to the function argument of the same name
def post_page(post_id: int, request: Request):     # : int → FastAPI converts the URL text to int AND validates it
    for post in posts:
        if post.get("id") == post_id:
            title = post["title"][:50]               # first 50 characters of the title

            return templates.TemplateResponse(
                request=request,
                name="post.html",
                context={
                    "post": post,
                    "title": title,
                },
            )

    # Runs only when no matching post was found
    raise HTTPException(
        status_code=404,
        detail="Post not found",
    )
# /posts/1    → 200 post page
# /posts/999  → 404 → goes to the HTTPException handler below (error.html)
# /posts/abc  → 422 → goes to the RequestValidationError handler below ("abc" isn't an int)


# ── API (JSON) ROUTES ─────────────────────────

@app.get("/api/posts", name = "JSON")
def get_posts():
    return posts                         # → list of dicts, sent as JSON

@app.get("/api/posts/{post_id}")
def get_post(post_id: int):

    for post in posts:
        if post.get("id")   == post_id:
            return post                  # → single dict, sent as JSON
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,          # named constant — same as 404
        detail="Post not found"
    )    
# /api/posts/2    → 200 {"id": 2, ...}
# /api/posts/999  → 404 {"detail": "Post not found"}


# ── STARLETTEHTTPEXCEPTION HANDLER ────────────

@app.exception_handler(Starlette_HTTP_Exception)        # runs whenever an HTTP exception is raised anywhere in the app
def general_http_exception_handler(request: Request, exception: Starlette_HTTP_Exception):
    message = (
        exception.detail
        if exception.detail
        else "An error occurred. Please check your request and try again."
    )

    if request.url.path.startswith("/api"):          # API callers get JSON...
        return JSONResponse(
            status_code=exception.status_code,
            content={"detail": message},
        )
    return templates.TemplateResponse(               # ...browser pages get an HTML error page
        request,
        "error.html",
        {
            "status_code": exception.status_code,
            "title": exception.status_code,
            "message": message,
        },
        status_code=exception.status_code,           # without this the error page would be sent with status 200
    )
# why Starlette's class and not FastAPI's? → it also catches errors Starlette raises itself
#   (e.g. 404 for a URL that doesn't exist at all) — FastAPI's HTTPException is a subclass, so it's caught too
#   a handler on FastAPI's HTTPException alone would NOT catch the unknown-URL 404
# /posts/999     → 404 HTML error page ("Post not found")
# /api/posts/999 → 404 {"detail": "Post not found"}
# /nope          → 404 HTML error page ("Not Found")
# /api/nope      → 404 {"detail": "Not Found"}


# ── REQUEST VALIDATION ERROR HANDLER ────────────

@app.exception_handler(RequestValidationError)       # raised when request data fails validation (e.g. post_id="abc" for an int)
def validation_exception_handler(request: Request, exception: RequestValidationError):
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exception.errors()},  # errors() → list of dicts describing what failed and where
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
# /api/posts/abc → 422 {"detail": [{"type": "int_parsing", "loc": ["path", "post_id"], "msg": "Input should be a valid integer...", ...}]}
# /posts/abc     → 422 HTML error page ("Invalid request. Please check your input and try again.")
# HTTP_422_UNPROCESSABLE_CONTENT is the newer name — older code uses HTTP_422_UNPROCESSABLE_ENTITY (now deprecated, gives a warning)