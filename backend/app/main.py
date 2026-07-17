import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.database.init_db import init_db
from backend.app.api import documents, nodes, selections, qa, staleness

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize database tables on startup
logger.info("Initializing database tables...")
try:
    init_db()
    logger.info("Database tables initialized successfully.")
except Exception as e:
    logger.error(f"Error initializing database: {e}")

# Create FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Backend AI Document Engineering System for PDF parsing, hierarchy preservation, version control, and QA test case generation.",
    version="1.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(documents.router, tags=["Documents"])
app.include_router(nodes.router, prefix="/nodes", tags=["Nodes"])
app.include_router(selections.router, prefix="/selection", tags=["Selections"])
app.include_router(qa.router, tags=["QA Generation"])
app.include_router(staleness.router, tags=["Staleness"])

@app.get("/")
def read_root():
    return {
        "status": "online",
        "message": f"Welcome to the {settings.PROJECT_NAME}",
        "docs_url": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
