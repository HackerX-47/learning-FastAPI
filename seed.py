
from database import SessionLocal, engine, Base
import models
from data import posts

Base.metadata.create_all(bind=engine)

with SessionLocal() as db:

    # Create initial user if one doesn't exist
    user = db.query(models.User).filter_by(
        username="admin"
    ).first()

    if user is None:
        user = models.User(
            username="admin",
            email="admin@example.com"
        )
        db.add(user)
        db.flush()  # Generates user.id without committing yet

    # Seed posts only if none exist
    if db.query(models.Post).first() is None:

        new_posts = [
            models.Post(
                title=post["title"],
                content=post["content"],
                user_id=user.id
            )
            for post in posts
        ]

        db.add_all(new_posts)

    db.commit()

    print("Database seeding completed!")
