import os
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.openapi.docs import get_swagger_ui_html, get_redoc_html
from fastapi.openapi.utils import get_openapi
from contextlib import asynccontextmanager
import secrets

# Загрузка переменных окружения
from dotenv import load_dotenv
load_dotenv()

# Конфигурация
MODE = os.getenv("MODE", "DEV")  # DEV или PROD
DOCS_USER = os.getenv("DOCS_USER", "admin")
DOCS_PASSWORD = os.getenv("DOCS_PASSWORD", "docs123")

def authenticate_docs(credentials: HTTPBasicCredentials = Depends(HTTPBasic())):
    """Аутентификация для доступа к документации."""
    correct_username = secrets.compare_digest(credentials.username, DOCS_USER)
    correct_password = secrets.compare_digest(credentials.password, DOCS_PASSWORD)
    
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return True

# Создание приложения с условной документацией
if MODE == "PROD":
    # В PROD режиме документация полностью отключена
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    
    @app.get("/docs", include_in_schema=False)
    @app.get("/redoc", include_in_schema=False)
    @app.get("/openapi.json", include_in_schema=False)
    async def not_found():
        raise HTTPException(status_code=404, detail="Not Found")
        
elif MODE == "DEV":
    # В DEV режиме документация защищена Basic Auth
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    
    @app.get("/docs", include_in_schema=False)
    async def get_docs(auth: bool = Depends(authenticate_docs)):
        return get_swagger_ui_html(openapi_url="/openapi.json", title="API Docs")
    
    @app.get("/openapi.json", include_in_schema=False)
    async def get_openapi_endpoint(auth: bool = Depends(authenticate_docs)):
        return get_openapi(title="My API", version="1.0.0", routes=app.routes)
    
    # Redoc скрыт в DEV режиме
    @app.get("/redoc", include_in_schema=False)
    async def redoc_hidden():
        raise HTTPException(status_code=404, detail="Not Found")
else:
    raise ValueError(f"Invalid MODE value: {MODE}. Use DEV or PROD")

# Пример защищенного маршрута
@app.get("/secret")
async def get_secret():
    return {"message": "This is a protected resource"}

@app.get("/public")
async def get_public():
    return {"message": "This is public"}