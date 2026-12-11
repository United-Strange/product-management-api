from sqlalchemy import text

from app.database import engine


with engine.connect() as connection:
    result = connection.scalar(text("SELECT 1"))

print(f"Database connection successful: {result}")