
import asyncio

from database import AsyncSessionLocal, engine, Base
import models
from data import posts
from sqlalchemy import select


async def seed():

    # Create tables if they don't exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:

        # Create initial user if one doesn't exist
        result = await db.execute(
            select(models.User).where(
                models.User.username == "admin"
            )
        )
        user = result.scalars().first()

        if user is None:
            user = models.User(
                username="admin",
                email="admin@example.com"
            )
            db.add(user)
            await db.flush()  # Generates user.id without committing

        # Seed posts only if none exist
        result = await db.execute(
            select(models.Post).limit(1)
        )

        if result.scalars().first() is None:

            new_posts = [
                models.Post(
                    title=post["title"],
                    content=post["content"],
                    user_id=user.id
                )
                for post in posts
            ]

            db.add_all(new_posts)

        await db.commit()

        print("Database seeding completed!")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
