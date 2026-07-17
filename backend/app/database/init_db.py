from backend.app.database.session import engine
# Import all models to register them on Base.metadata
from backend.app.models import Base

def init_db():
    Base.metadata.create_all(bind=engine)

if __name__ == "__main__":
    print("Initializing database tables...")
    init_db()
    print("Database tables initialized successfully!")
