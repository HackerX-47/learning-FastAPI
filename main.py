# ─────────────────────────────────────────────
#  FASTAPI — HTML FRONTEND WITH JINJA2 TEMPLATES
# ─────────────────────────────────────────────

# HTML Frontend for Your API - Jinja2 Templates

# Jinja2: A template engine for Python that lets you generate text, especially HTML pages, dynamically using Python data.
# you need a templates folder if you want to use Jinja2 with separate HTML template files, as in our FastAPI example.
# TemplateResponse() — a method of the Jinja2Templates object (templates.TemplateResponse) that renders an HTML template
#                      using Jinja2 and returns the generated HTML to the browser as an HTTP response.
# jinja2 must be installed → pip install jinja2  (already included with fastapi[standard])


# ── IMPORTS ───────────────────────────────────

from fastapi import FastAPI, Request             # Request → the incoming HTTP request (TemplateResponse needs it)
from fastapi.templating import Jinja2Templates   # loads and renders HTML templates using Jinja2
from fastapi.staticfiles import StaticFiles      # serves static files such as CSS, JavaScript, and images

# from fastapi.responses import HTMLResponse --> don't need since we are using templates
#   (HTMLResponse was for returning an HTML string straight from the route; templates replace that)


# ── APP / TEMPLATES / STATIC FILES ────────────

app = FastAPI()
templates = Jinja2Templates(directory="templates")     # folder holding the .html templates — relative to where you launch the server (cwd)

app.mount(                                             # mount → attaches a separate mini-app at a URL prefix
    "/static",                                         # URL prefix → files are served at /static/...
    StaticFiles(directory="static"),                   # folder on disk with CSS / JS / images — must exist at startup
    name="static",                                     # name → lets templates build URLs with url_for('static', path=...)
)


# ── SAMPLE DATA ───────────────────────────────

# in-memory list of dicts — stand-in for a database
posts: list[dict] = [
    {
        "id": 1, 
        "author": "Omkar Singh",
        "title": "FastAPI is Useful tool",
        "content": "This framework is really easy to use and super fast.",
        "date_posted": "October 20, 2026",
    },
    {
        "id": 2,
        "author": "Jane Doe",
        "title": "Python is Great for Web Development",
        "content": "Python is a great language for web development, and FastAPI makes it even better.",
        "date_posted": "October 21, 2026",
    },
] 


# ── HTML ROUTE (TEMPLATE) ─────────────────────

@app.get("/", name = "home")           # name= → lets you refer to this route in templates with url_for('home')
@app.get("/posts", name = "posts")     # stacked decorators → one function serves both URLs
def home(request: Request):

    return templates.TemplateResponse(
        request=request, 
        name="home.html",              # file inside templates/
        context={                      # each key becomes a variable inside the template: {{ posts }}, {{ title }}
            "posts" : posts, 
            "title" : " Home",
        },
    ) 

    # request: The incoming HTTP request received by FastAPI.
    # name: The filename of the HTML template to render.
    # context: A dictionary containing Python data to pass to the Jinja2 template.


# ── API (JSON) ROUTE ──────────────────────────

@app.get("/api/posts")
def get_posts():
    return posts                       # → list of dicts, sent as JSON (same data as home(), but no HTML)