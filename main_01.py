# ─────────────────────────────────────────────
#  FASTAPI — BASICS (LECTURE 1)
# ─────────────────────────────────────────────

from fastapi import FastAPI
from fastapi.responses import HTMLResponse


# ── CONCEPTS ──────────────────────────────────

# FastAPI: A Python web framework used to build APIs quickly, with automatic data validation, serialization, and interactive API documentation.
# Route: A rule that tells your application what to do when a request comes to a particular URL using a particular HTTP method.
# Server: A program or computer that waits for requests from other programs or computers and responds to them.
# An API endpoint is a defined entry point through which another program can request data or ask your application to do something.
# FastAPI connects that incoming request to your Python function and sends the result back.


# ── RUNNING THE APP ───────────────────────────

# to run the application, do "fastapi dev main.py" in terminal            → serves at http://127.0.0.1:8000
# With fastapi dev: You're developing your application. If you change your Python code and save the file, the server automatically reloads so you can test the change without manually restarting it.
# With fastapi run: You're running the application in a production-oriented configuration. It doesn't automatically reload when you edit files, and by default it listens on 0.0.0.0, accepting connections through the machine's available network interfaces.
#                                                                         → serves at http://0.0.0.0:8000

# interactive docs are generated automatically → http://localhost:8000/docs (Swagger UI) and /redoc


# ── APP + SAMPLE DATA ─────────────────────────

app = FastAPI()                          # the application instance — routes attach to it

posts: list[dict] = [
    {
        "id": 1,
        "author": "Corey Schafer",
        "title": "FastAPI is Awesome",
        "content": "This framework is really easy to use and super fast.",
        "date_posted": "April 20, 2025",
    },
    {
        "id": 2,
        "author": "Jane Doe",
        "title": "Python is Great for Web Development",
        "content": "Python is a great language for web development, and FastAPI makes it even better.",
        "date_posted": "April 21, 2025",
    },
]


# ── HTML ROUTE ────────────────────────────────

# home route
# @app.get("/")

# Register this endpoint, but don't include it in the generated API documentation.
@app.get("/", response_class=HTMLResponse, include_in_schema=True)       # True  → listed in /docs
@app.get("/posts", response_class=HTMLResponse, include_in_schema=False) # False → still works, but hidden from /docs
def home():                              # one function, two URLs (stacked decorators)

    # When you open http://localhost:8000/ in your browser, FastAPI sends you a response containing:
    # return {"message": "Hello World"}       # -> a dict -- FastAPI will automatically convert it to json
    # You aren't getting a Python dictionary directly in your browser. You're receiving an HTTP response whose body contains JSON.
    # The browser displays the response it receives.

    return f"<h1>{posts[0]['title']}</h1>"   # → <h1>FastAPI is Awesome</h1>   (text/html, same for / and /posts)


# ── API (JSON) ROUTE ──────────────────────────

@app.get("/api/posts")
def get_posts():
    return posts                         # → list of dicts, sent as JSON (application/json)