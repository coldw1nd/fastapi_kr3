import os
import secrets
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import sqlite3

load_dotenv()
MODE = os.getenv("MODE", "PROD")
DOCS_USER = os.getenv("DOCS_USER", "admin")
DOCS_PASSWORD = os.getenv("DOCS_PASSWORD", "secret")

limiter = Limiter(key_func=get_remote_address)

app_kwargs = {}
if MODE == "PROD":
    app_kwargs = {"openapi_url": None, "docs_url": None, "redoc_url": None}
else:
    app_kwargs = {"docs_url": None, "redoc_url": None, "openapi_url": None}

app = FastAPI(**app_kwargs)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

security = HTTPBasic()

if MODE == "DEV":
    def get_current_username(credentials: HTTPBasicCredentials = Depends(security)):
        correct_username = secrets.compare_digest(credentials.username, DOCS_USER)
        correct_password = secrets.compare_digest(credentials.password, DOCS_PASSWORD)
        if not (correct_username and correct_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Basic"},
            )
        return credentials.username

    @app.get("/docs", include_in_schema=False)
    async def get_documentation(username: str = Depends(get_current_username)):
        return get_swagger_ui_html(openapi_url="/openapi.json", title="docs")

    @app.get("/openapi.json", include_in_schema=False)
    async def openapi(username: str = Depends(get_current_username)):
        return get_openapi(title="FastAPI", version="1.0.0", routes=app.routes)

@app.get("/docs", include_in_schema=False)
@app.get("/redoc", include_in_schema=False)
@app.get("/openapi.json", include_in_schema=False)
async def disabled_docs():
    raise HTTPException(status_code=404, detail="Not Found")


from database import get_db_connection
from models import UserCreate, TodoCreate, TodoUpdate
from auth import get_password_hash, verify_password, create_access_token, get_current_user, require_role

@app.post("/register", status_code=201)
@limiter.limit("1/minute")
def register(request: Request, user: UserCreate):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users WHERE username = ?", (user.username,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=409, detail="User already exists")
    
    hashed_pwd = get_password_hash(user.password)
    cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                   (user.username, hashed_pwd, 'user'))
    conn.commit()
    conn.close()
    return {"message": "New user created"}

@app.post("/login")
@limiter.limit("5/minute")
def login(request: Request, user: UserCreate):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (user.username,))
    db_user = cursor.fetchone()
    conn.close()

    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Authorization failed")
    
    token = create_access_token({"sub": db_user["username"], "role": db_user["role"]})
    return {"access_token": token, "token_type": "bearer"}

@app.get("/protected_resource")
def protected_resource(current_user: dict = Depends(require_role(["admin", "user"]))):
    return {"message": "Access granted", "user": current_user["username"], "role": current_user["role"]}

@app.get("/admin_only")
def admin_only(current_user: dict = Depends(require_role(["admin"]))):
    return {"message": "Hello, Admin!"}

@app.post("/todos", status_code=201)
def create_todo(todo: TodoCreate):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO todos (title, description, completed) VALUES (?, ?, ?)",
                   (todo.title, todo.description, False))
    conn.commit()
    todo_id = cursor.lastrowid
    conn.close()
    return {"id": todo_id, "title": todo.title, "description": todo.description, "completed": False}

@app.get("/todos/{todo_id}")
def read_todo(todo_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
    todo = cursor.fetchone()
    conn.close()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    return dict(todo)

@app.put("/todos/{todo_id}")
def update_todo(todo_id: int, todo: TodoUpdate):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Todo not found")
    
    cursor.execute("UPDATE todos SET title = ?, description = ?, completed = ? WHERE id = ?",
                   (todo.title, todo.description, todo.completed, todo_id))
    conn.commit()
    conn.close()
    return {"id": todo_id, "title": todo.title, "description": todo.description, "completed": todo.completed}

@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Todo not found")
    
    cursor.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    conn.close()
    return {"message": "Todo successfully deleted"}