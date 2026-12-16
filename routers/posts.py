from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

import models
from config import settings
from database import get_db
from schemas import PostCreate, PostResponse, PostUpdate, PaginatedPostsResponse
from auth import CurrentUser

router = APIRouter()


# ── POSTS API ─────────────────────────────────

# GET all posts JSON
@router.get(
    "", 
    response_model=PaginatedPostsResponse
)
async def get_posts(
    db:     Annotated[AsyncSession, Depends(get_db)],
    skip:   Annotated[int, Query(ge=0)] = 0,
    limit:  Annotated[int, Query(ge=1, le=100)] = settings.posts_per_page,
):

# 1. skip — How many posts to skip
# It tells the database how many records to ignore before starting to fetch.
# 2. limit — Maximum number of posts to fetch
# It specifies the maximum number of records to return.
# 3. has_more — a boolean value (True or False) that tells the frontend whether more posts are available after the current batch.

    count_result = await db.execute(select(func.count()).select_from(models.Post))
    total = count_result.scalar() or 0

    result = await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.author))
        .order_by(models.Post.date_posted.desc())
        .offset(skip)
        .limit(limit),
    )
    posts = result.scalars().all()

    has_more = skip + len(posts) < total

    return PaginatedPostsResponse(
        posts=[PostResponse.model_validate(post) for post in posts],
        total=total,
        skip=skip,
        limit=limit,
        has_more=has_more,
    )

# CREATE a new post
@router.post(
    "",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_post(
    post: PostCreate, 
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):

    # NEW POST contents
    new_post = models.Post(
        title=post.title,
        content=post.content,
        user_id=current_user.id,

    )
    print("Creating post for user:", current_user.id)

    db.add(new_post)
    await db.commit()
    await db.refresh(new_post, attribute_names=["author"])

    return new_post


# GET a post
@router.get(
    "/{post_id}", 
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
@router.put(
    "/{post_id}", 
    response_model=PostResponse
)
async def update_post_full(
    post_id: int,
    post_data: PostCreate,              # new data
    current_user: CurrentUser,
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

    if post.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Not authorised to update this post"
        )

    # CHANGE
    post.title = post_data.title
    post.content = post_data.content

    await db.commit()
    await db.refresh(post, attribute_names=["author"])

    return post


# EDIT some part of the post
# PATCH = partial update → the body is a PostUpdate (every field optional)
@router.patch(
    "/{post_id}", 
    response_model=PostResponse
)
async def update_post_partial(
    post_id: int,
    post_data: PostUpdate,
    current_user: CurrentUser,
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

    if post.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Not authorised to update this post"
        )

    # This code updates only the fields the user actually provided, without changing the other fields of the existing post.
    update_data = post_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(post, field, value)

    await db.commit()
    await db.refresh(post, attribute_names=["author"])
    return post


# DELETE post
@router.delete(
    "/{post_id}", 
    status_code=status.HTTP_204_NO_CONTENT
)
async def delete_post(
    post_id: int, 
    current_user: CurrentUser,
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

    if post.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Not authorised to delete this post"
        )

    await db.delete(post)
    await db.commit()
