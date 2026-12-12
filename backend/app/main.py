from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.auth import router
from app.bookings import router as bookings_router
from app.events import router as events_router

app = FastAPI()
app.include_router(router)
app.include_router(events_router)
app.include_router(bookings_router)


@app.exception_handler(RequestValidationError)
async def validation_error(request, error):
    details = [
        {key: item[key] for key in ("loc", "msg", "type")}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details})


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
