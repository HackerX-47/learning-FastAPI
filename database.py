from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# create_engine: Creates an Engine object that manages SQLAlchemy's communication with your database.
# DeclarativeBase: Provides the base class for defining ORM models, which map Python classes to database tables.
# sessionmaker: A factory that creates database sessions with predefined settings.

SQLALCHEMY_DATABASE_URL = "sqlite:///./blog.db"


# sqlite    -  The database system
# ///       -  Indicates a relative filesystem path for this SQLite URL
# ./blog.db -  A file named blog.db in the current working directory

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

# What does check_same_thread=False mean?
# SQLite's Python driver normally restricts a connection to the thread that created it. Setting this to False disables that particular restriction, which is useful in some FastAPI configurations where execution may involve different threads.

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    with SessionLocal() as db:
        try:
            yield db
        finally:
            db.close()

# - SQLite database (blog.db): The storage room where your blog posts are kept.
# - Engine: The component that knows how to communicate with the database.
# - Session (db): A workspace for performing database operations, such as querying, inserting, updating, and deleting posts.
# - Base: The foundation for defining Python classes that represent database tables.
# - get_db(): Provides a database session to a request handler and ensures the session is closed afterward.