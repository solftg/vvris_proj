from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.database import init_db
from app.routes import auth, comments, pages, tickets

app = FastAPI(title="Ticket System")
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(auth.router)
app.include_router(pages.router)
app.include_router(tickets.router)
app.include_router(comments.router)


@app.on_event("startup")
def startup():
    init_db()


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code in (401, 403):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail or ("Требуется авторизация" if exc.status_code == 401 else "Нет доступа")},
        )
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

