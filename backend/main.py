import os
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Ensure the backend directory is in the sys.path so 'app' is importable
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.routes import (
    auth_router,
    stadiums_router,
    bookings_router,
    find_matches_router,
    reviews_router,
    admin_router
)

app = FastAPI(title="SportField Booking API", version="1.0.0")

# Enable CORS for frontend flexibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include REST routers
app.include_router(auth_router)
app.include_router(stadiums_router)
app.include_router(bookings_router)
app.include_router(find_matches_router)
app.include_router(reviews_router)
app.include_router(admin_router)

# Resolve directories relative to main.py
FRONTEND_DIR = os.path.join(os.path.dirname(BACKEND_DIR), "frontend")
ASSETS_DIR = os.path.join(FRONTEND_DIR, "assets")

# Mount frontend assets (CSS, JS, images)
app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")

# Serve index.html at root
@app.get("/")
def read_root():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

if __name__ == "__main__":
    import uvicorn
    # Start uvicorn server pointing to main.py
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True, reload_dirs=[BACKEND_DIR])
