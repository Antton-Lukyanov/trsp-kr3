from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel
from typing import Optional
from database import get_db_connection

app = FastAPI()

class TodoCreate(BaseModel):
    title: str
    description: str

class TodoUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None

class TodoResponse(BaseModel):
    id: int
    title: str
    description: str
    completed: bool

@app.post("/todos", status_code=status.HTTP_201_CREATED, response_model=TodoResponse)
async def create_todo(todo: TodoCreate):
    """Создание нового Todo."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO todos (title, description) VALUES (?, ?)",
            (todo.title, todo.description)
        )
        conn.commit()
        todo_id = cursor.lastrowid
        
        cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
        new_todo = cursor.fetchone()
        
        return TodoResponse(
            id=new_todo["id"],
            title=new_todo["title"],
            description=new_todo["description"],
            completed=bool(new_todo["completed"])
        )

@app.get("/todos/{todo_id}", response_model=TodoResponse)
async def get_todo(todo_id: int):
    """Получение Todo по ID."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
        todo = cursor.fetchone()
        
        if not todo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo not found"
            )
        
        return TodoResponse(
            id=todo["id"],
            title=todo["title"],
            description=todo["description"],
            completed=bool(todo["completed"])
        )

@app.put("/todos/{todo_id}", response_model=TodoResponse)
async def update_todo(todo_id: int, todo_update: TodoUpdate):
    """Обновление Todo по ID."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Проверяем существование
        cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
        todo = cursor.fetchone()
        if not todo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo not found"
            )
        
        # Формируем запрос на обновление
        updates = []
        values = []
        
        if todo_update.title is not None:
            updates.append("title = ?")
            values.append(todo_update.title)
        if todo_update.description is not None:
            updates.append("description = ?")
            values.append(todo_update.description)
        if todo_update.completed is not None:
            updates.append("completed = ?")
            values.append(1 if todo_update.completed else 0)
        
        if updates:
            values.append(todo_id)
            query = f"UPDATE todos SET {', '.join(updates)} WHERE id = ?"
            cursor.execute(query, values)
            conn.commit()
        
        # Получаем обновленный Todo
        cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
        updated_todo = cursor.fetchone()
        
        return TodoResponse(
            id=updated_todo["id"],
            title=updated_todo["title"],
            description=updated_todo["description"],
            completed=bool(updated_todo["completed"])
        )

@app.delete("/todos/{todo_id}")
async def delete_todo(todo_id: int):
    """Удаление Todo по ID."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo not found"
            )
        
        cursor.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
        conn.commit()
        
        return {"message": "Todo deleted successfully"}

@app.get("/todos")
async def get_all_todos():
    """Получение всех Todo (для проверки)."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM todos")
        todos = cursor.fetchall()
        return [
            TodoResponse(
                id=todo["id"],
                title=todo["title"],
                description=todo["description"],
                completed=bool(todo["completed"])
            )
            for todo in todos
        ]