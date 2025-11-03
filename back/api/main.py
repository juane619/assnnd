import uvicorn

from back.api.routers.routers import router
from fastapi import FastAPI


app = FastAPI(
    title="Farm Sensor API",
    version="0.1.0",
    description="Endpoints to create cows and register sensors data",
)

app.include_router(router)

def run() -> None:
    uvicorn.run("back.api.main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    run()