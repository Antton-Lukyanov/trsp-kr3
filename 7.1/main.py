from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from enum import Enum
import jwt
import datetime
from typing import List, Optional

app = FastAPI()
security = HTTPBearer()

# Конфигурация JWT
SECRET_KEY = "your-secret-key"
ALGORITHM = "HS256"

# Роли пользователей
class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"

# In-memory база данных пользователей
users_db = {
    "admin_user": {
        "username": "admin_user",
        "password": "admin123",
        "role": UserRole.ADMIN
    },
    "regular_user": {
        "username": "regular_user",
        "password": "user123",
        "role": UserRole.USER
    },
    "guest_user": {
        "username": "guest_user",
        "password": "guest123",
        "role": UserRole.GUEST
    }
}

# In-memory база данных ресурсов
resources_db = [
    {"id": 1, "title": "Resource 1", "content": "Content 1"},
    {"id": 2, "title": "Resource 2", "content": "Content 2"},
    {"id": 3, "title": "Resource 3", "content": "Content 3"},
]

class LoginRequest(BaseModel):
    username: str
    password: str

class ResourceCreate(BaseModel):
    title: str
    content: str

class ResourceUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None

def create_access_token(username: str, role: UserRole) -> str:
    """Создание JWT токена с ролью пользователя."""
    payload = {
        "sub": username,
        "role": role,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=30)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Получение текущего пользователя из токена."""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        role = payload.get("role")
        if username is None or role is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return {"username": username, "role": role}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

def require_role(required_roles: List[UserRole]):
    """Декоратор для проверки роли пользователя."""
    def role_checker(current_user: dict = Depends(get_current_user)):
        if current_user["role"] not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {required_roles}"
            )
        return current_user
    return role_checker

# Эндпоинты
@app.post("/login")
async def login(request: LoginRequest):
    """Логин и получение JWT токена с ролью."""
    user = users_db.get(request.username)
    if not user or user["password"] != request.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    access_token = create_access_token(request.username, user["role"])
    return {"access_token": access_token, "token_type": "bearer", "role": user["role"]}

# Доступно для всех аутентифицированных пользователей
@app.get("/protected_resource")
async def get_resources(current_user: dict = Depends(require_role([UserRole.ADMIN, UserRole.USER, UserRole.GUEST]))):
    """Получение всех ресурсов (доступно всем аутентифицированным)."""
    return {"resources": resources_db, "user": current_user}

# Только для чтения (доступно USER и GUEST)
@app.get("/resources/{resource_id}")
async def get_resource(
    resource_id: int,
    current_user: dict = Depends(require_role([UserRole.USER, UserRole.GUEST]))
):
    """Получение конкретного ресурса (USER и GUEST)."""
    resource = next((r for r in resources_db if r["id"] == resource_id), None)
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    return resource

# Обновление ресурса (только USER)
@app.put("/resources/{resource_id}")
async def update_resource(
    resource_id: int,
    update_data: ResourceUpdate,
    current_user: dict = Depends(require_role([UserRole.USER]))
):
    """Обновление ресурса (только USER)."""
    resource = next((r for r in resources_db if r["id"] == resource_id), None)
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    
    if update_data.title:
        resource["title"] = update_data.title
    if update_data.content:
        resource["content"] = update_data.content
    
    return {"message": "Resource updated", "resource": resource}

# Создание ресурса (только ADMIN)
@app.post("/resources", status_code=status.HTTP_201_CREATED)
async def create_resource(
    resource: ResourceCreate,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Создание нового ресурса (только ADMIN)."""
    new_id = max([r["id"] for r in resources_db]) + 1 if resources_db else 1
    new_resource = {
        "id": new_id,
        "title": resource.title,
        "content": resource.content
    }
    resources_db.append(new_resource)
    return {"message": "Resource created", "resource": new_resource}

# Удаление ресурса (только ADMIN)
@app.delete("/resources/{resource_id}")
async def delete_resource(
    resource_id: int,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Удаление ресурса (только ADMIN)."""
    resource = next((r for r in resources_db if r["id"] == resource_id), None)
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    
    resources_db.remove(resource)
    return {"message": "Resource deleted"}