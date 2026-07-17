import os
from dotenv import load_dotenv

# Load env file
load_dotenv()

class Settings:
    PROJECT_NAME: str = "AI Document Versioning & QA Generation System"
    API_V1_STR: str = "/api/v1"
    
    # Databases
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./doc_versioning_qa.db")
    
    # Gemini LLM Settings
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    
    # Storage Settings
    DATA_DIR: str = os.getenv("DATA_DIR", "backend/data")
    QA_STORAGE_DIR: str = os.getenv("QA_STORAGE_DIR", "backend/data/qa_selections")

settings = Settings()

# Ensure directories exist
os.makedirs(settings.DATA_DIR, exist_ok=True)
os.makedirs(settings.QA_STORAGE_DIR, exist_ok=True)
