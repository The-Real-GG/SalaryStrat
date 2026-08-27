from fastapi import FastAPI
from backend.app.configuration.database import engine, Base
from backend.app.models.user import User

# from app.routers import robots
from backend.app.routers import users

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Oil Testing Fleet Server",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "server": "Fleet Server",
        "status": "Running"
    }


app.include_router(
    users.router, prefix="/robots", tags=["Robots"]

)
