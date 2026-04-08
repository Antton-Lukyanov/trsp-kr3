from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel
from database import get_db_connection
import sqlite3

app = FastAPI()

class User(BaseModel):
    username: str
    password: str

@app.post("/register", status_code=status.HTTP_201_CREATED)
async def register_user(user: User):
    """Регистрация нового пользователя."""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (user.username, user.password)
            )
            conn.commit()
        return {"message": "User registered successfully!"}
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists"
        )

@app.get("/users")
async def get_all_users():
    """Получение всех пользователей (для проверки)."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username FROM users")
        users = cursor.fetchall()
        return [dict(user) for user in users]