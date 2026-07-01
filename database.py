import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

# Memuat variabel lingkungan dari file .env
load_dotenv()

SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL")

# Membangun mesin koneksi
engine = create_engine(SQLALCHEMY_DATABASE_URL)

# Membuat sesi interaksi database
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class untuk pewarisan model
Base = declarative_base()