from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

app = FastAPI()
security = HTTPBasic()

# Правильные учетные данные (для примера)
VALID_USERNAME = "admin"
VALID_PASSWORD = "secret123"

def authenticate_user(credentials: HTTPBasicCredentials = Depends(security)):
    """
    Зависимость для аутентификации пользователя.
    Проверяет имя пользователя и пароль.
    """
    correct_username = credentials.username == VALID_USERNAME
    correct_password = credentials.password == VALID_PASSWORD
    
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username

@app.get("/secret")
async def get_secret_message(username: str = Depends(authenticate_user)):
    """
    Защищенная конечная точка, доступная только после аутентификации.
    """
    return {"message": "You got my secret, welcome"}