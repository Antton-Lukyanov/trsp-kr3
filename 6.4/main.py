from fastapi import FastAPI, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import jwt
import datetime
import random

app = FastAPI()
security = HTTPBearer()

# Конфигурация JWT
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Заглушка для аутентификации пользователя
def authenticate_user(username: str, password: str) -> bool:
    """Простая проверка учетных данных (заглушка)."""
    # В реальном приложении здесь была бы проверка в БД
    valid_users = {
        "john_doe": "securepassword123",
        "alice": "alice123"
    }
    return valid_users.get(username) == password

# Создание JWT токена
def create_access_token(username: str) -> str:
    payload = {
        "sub": username,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        "iat": datetime.datetime.utcnow()
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

# Проверка JWT токена
def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return username
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

class LoginRequest(BaseModel):
    username: str
    password: str

@app.post("/login")
async def login(request: LoginRequest):
    """Логин и получение JWT токена."""
    if not authenticate_user(request.username, request.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    access_token = create_access_token(request.username)
    return {"access_token": access_token}

@app.get("/protected_resource")
async def protected_resource(username: str = Depends(verify_token)):
    """Защищенный ресурс, требующий JWT токен."""
    return {"message": f"Access granted for user: {username}"}