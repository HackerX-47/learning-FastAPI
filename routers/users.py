from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

import models
from database import get_db
from schemas import PostResponse, UserCreate, UserResponse, UserUpdate

router = APIRouter()
# path is router is relative

# ── USERS API ─────────────────────────────────

# CREATE a new user
@router.post(
    "",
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


# GET user
@router.get(
    "/{user_id}", 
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
@router.get(
    "/{user_id}/posts", 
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
        .where(models.Post.user_id == user_id)
        .order_by(models.Post.date_posted.desc()),
    )
    posts = result.scalars().all()

    return posts


# UPDATE each user
@router.patch("/{user_id}", response_model=UserResponse)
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
@router.delete(
    "/{user_id}", 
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
