# Complete CRUD Operations

from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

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

Base.metadata.create_all(bind=engine)
# Creates all database tables defined in SQLAlchemy models if they do not already exist.

app = FastAPI()
# Creates the FastAPI application instance.

app.mount("/static", StaticFiles(directory="static"), name="static")
# Serves static files such as CSS, JavaScript, and images from the "static" folder.
app.mount("/media", StaticFiles(directory="media"), name="media")
# Serves uploaded or other media files from the "media" folder.

templates = Jinja2Templates(directory="templates")
# Configures Jinja2 to render HTML templates stored in the "templates" folder.

# @app.get("/items")                    - Handles HTTP GET    requests, usually to retrieve or read data.
# @app.post("/items")                   - Handles HTTP POST   requests, usually to create new data.
# @app.put("/items/{item_id}")          - Handles HTTP PUT    requests, usually to replace an existing resource completely.
# @app.patch("/items/{item_id}")        - Handles HTTP PATCH  requests, usually to update specific fields of a resource.
# @app.delete("/items/{item_id}")       - Handles HTTP DELETE requests, usually to delete a resource.
# @app.exception_handler(ExceptionType) - Defines a custom handler for a specific exception, allowing you to control the error response.

# request: Request                          -> Provides access to the incoming HTTP request, including headers, cookies, URL, and client information.
# db: Annotated[Session, Depends(get_db)]   -> Injects a database session into the function using get_db, allowing you to query or modify the database.

# GET /  (HOME)
# GET /posts
@app.get("/", name="home")
@app.get("/posts", name="posts")
def home(
    request: Request, 
    db: Annotated[Session, Depends(get_db)]
):

    result = db.execute(select(models.Post))
    # Executes a SQLAlchemy query to retrieve records from the Post table.
    # models.Post is a SQLAlchemy model class that represents a database table.
    posts = result.scalars().all()
    # Extracts all Post objects from the query result and stores them in a list.
    # .scalars() in SQLAlchemy is used to extract individual values or objects from the first column of each row in a query result.
    return templates.TemplateResponse(
        request,
        "home.html",
        {"posts": posts, "title": "Home"},
    )
    # Renders home.html using Jinja2, passing the list of posts and the page title to the template.


# GET POST PAGE
@app.get("/posts/{post_id}")
def post_page(
    request: Request, 
    post_id: int, 
    db: Annotated[Session, Depends(get_db)]
):

    result = db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()
    if post:
        title = post.title[:50]
        return templates.TemplateResponse(
            request,
            "post.html",
            {"post": post, "title": title},
        )
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")  


# GET specific user post's
@app.get("/users/{user_id}/posts", name="user_posts")
def user_posts_page(
    request: Request,
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
):

    # Find user
    result = db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Then find all the posts written by the user
    result = db.execute(select(models.Post).where(models.Post.user_id == user_id))
    posts = result.scalars().all()
    return templates.TemplateResponse(
        request,
        "user_posts.html",
        {"posts": posts, "user": user, "title": f"{user.username}'s Posts"},
    )


# CREATE a new user
@app.post(
    "/api/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    user: UserCreate, 
    db: Annotated[Session, Depends(get_db)]
):

    # SEARCH for a user with same name
    result = db.execute(select(models.User).where(models.User.username == user.username),)
    existing_user = result.scalars().first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists",
        )

    # Also for user with same email
    result = db.execute(select(models.User).where(models.User.email == user.email),)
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

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


# GET user
@app.get(
    "/api/users/{user_id}", 
    response_model=UserResponse
)
def get_user(
    user_id: int, 
    db: Annotated[Session, Depends(get_db)]
):

    # SEARCH in the users table
    result = db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if user:
        return user
    
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


# GET each user posts
@app.get(
    "/api/users/{user_id}/posts", 
    response_model=list[PostResponse]
    # response_model=list[PostResponse] is a FastAPI route argument used for response validation, serialization, and documentation. It tells FastAPI what structure the API should return: a list of PostResponse objects.
)
def get_user_posts(
    user_id: int, 
    db: Annotated[Session, Depends(get_db)]
):

    # FIND user
    result = db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # FIND all his posts
    result = db.execute(select(models.Post).where(models.Post.user_id == user_id))
    posts = result.scalars().all()

    return posts


# UPDATE each user
@app.patch("/api/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    user_update: UserUpdate,    # represents the new values the user wants to change or update.
    db: Annotated[Session, Depends(get_db)],
):

    # SEARCH user
    result = db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # UPDATE username
    if user_update.username is not None and user_update.username != user.username:

        # SEARCH whether the new one doesn't already exists
        result = db.execute(select(models.User).where(models.User.username == user_update.username),)
        existing_user = result.scalars().first()

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists",
            )

    if user_update.email is not None and user_update.email != user.email:

        # SEARCH whether the new email doesn't already exists
        result = db.execute(select(models.User).where(models.User.email == user_update.email),)
        existing_email = result.scalars().first()

        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

    # CHANGE 
    if user_update.username is not None:
        user.username = user_update.username
    if user_update.email is not None:
        user.email = user_update.email
    if user_update.image_file is not None:
        user.image_file = user_update.image_file

    db.commit()
    db.refresh(user)

    return user


# DELETE user
@app.delete(
    "/api/users/{user_id}", 
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_user(
    user_id: int, 
    db: Annotated[Session, Depends(get_db)]
):
    
    # SEARCH whether it exists
    result = db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    db.delete(user)
    db.commit()


# GET all posts JSON
@app.get("/api/posts", response_model=list[PostResponse])
def get_posts(db: Annotated[Session, Depends(get_db)]):

    result = db.execute(select(models.Post))
    posts = result.scalars().all()
    return posts


# CREATE a new post
@app.post(
    "/api/posts",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_post(
    post: PostCreate, 
    db: Annotated[Session, Depends(get_db)]
):

    # SEARCH for the user
    result = db.execute(select(models.User).where(models.User.id == post.user_id))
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
    db.commit()
    db.refresh(new_post)

    return new_post


# GET a post
@app.get(
    "/api/posts/{post_id}", 
    response_model=PostResponse
)
def get_post(
    post_id: int, 
    db: Annotated[Session, Depends(get_db)]
):

    # SEARCH post
    result = db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()

    if post:
        return post
    
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")


# EDIT whole post
@app.put("/api/posts/{post_id}", response_model=PostResponse)
def update_post_full(
    post_id: int,
    post_data: PostCreate,              # new data
    db: Annotated[Session, Depends(get_db)],
):

    # SEARCH for the post
    result = db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
        )

    # SEARCH for the user who has the ability to change the post
    if post_data.user_id != post.user_id:
        result = db.execute(select(models.User).where(models.User.id == post_data.user_id))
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

    db.commit()
    db.refresh(post)

    return post


# EDIT some part of the post
@app.patch("/api/posts/{post_id}", response_model=PostResponse)
def update_post_partial(
    post_id: int,
    post_data: PostUpdate,
    db: Annotated[Session, Depends(get_db)],
):

    # SEARCH the post
    result = db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
        )

    # This code updates only the fields the user actually provided, without changing the other fields of the existing post.
    update_data = post_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(post, field, value)

    db.commit()
    db.refresh(post)
    return post


# DELETE post
@app.delete(
    "/api/posts/{post_id}", 
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_post(
    post_id: int, 
    db: Annotated[Session, Depends(get_db)]
):

    # SEARCH post
    result = db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
        )

    db.delete(post)
    db.commit()


# EXCEPTION HANDLER

# It returns a JSON error for API routes and an HTML error page for normal website routes.
@app.exception_handler(StarletteHTTPException)
def general_http_exception_handler(
    request: Request, 
    exception: StarletteHTTPException
):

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


# handles invalid input sent by the client when it fails FastAPI's request validation.
@app.exception_handler(RequestValidationError)
def validation_exception_handler(
    request: Request, 
    exception: RequestValidationError
):
    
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