from fastapi import FastAPI

from app.routes.devices import router


app = FastAPI(title="NetPulse Hands-on 1")
app.include_router(router)
