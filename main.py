import os
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
from routes import router

# Initialize SQLite database schema and seed data
init_db()

app = FastAPI(
    title="Sammaynay Pharma - Bpair Absorbent Cotton Portal",
    description="Official Full-Stack B2B & Institutional Web Application for Sammaynay Pharma Pvt Ltd",
    version="1.0.0"
)

# CORS middleware for open integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include REST API routes
app.include_router(router)

# Mount Static Files (CSS, JS, Images)
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/", response_class=FileResponse)
def read_root():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

@app.get("/admin", response_class=FileResponse)
def read_admin():
    return FileResponse(os.path.join(STATIC_DIR, "admin.html"))

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "company": "Sammaynay Pharma Pvt Ltd",
        "product": "Bpair Absorbent Cotton",
        "location": "Kagal MIDC, Kolhapur, Maharashtra"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
