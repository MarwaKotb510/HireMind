import os
from pathlib import Path

from dotenv import load_dotenv


# ==========================================
# 1. Project Paths
# ==========================================

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Application directory
APP_DIR = BASE_DIR / "app"

# Knowledge Base directory
KB_DIR = BASE_DIR / "kb"

# Vector Store directory
VECTOR_STORE_DIR = BASE_DIR / "vector_store"


# ==========================================
# 2. Load Environment Variables
# ==========================================

ENV_FILE = BASE_DIR / ".env"

load_dotenv(ENV_FILE)


# ==========================================
# 3. Application Settings
# ==========================================

APP_NAME = "HireMind - Career Shift Coach"

APP_VERSION = "1.0.0"

DEBUG = os.getenv("DEBUG", "True").lower() == "true"


# ==========================================
# 4. Gemini API Configuration
# ==========================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

GEMINI_CHAT_MODEL = os.getenv(
    "GEMINI_CHAT_MODEL",
    "gemini-2.5-flash"
)

GEMINI_EMBEDDING_MODEL = os.getenv(
    "GEMINI_EMBEDDING_MODEL",
    "gemini-embedding-001"
)


# ==========================================
# 5. Knowledge Base Files
# ==========================================

CHUNKS_FILE = KB_DIR / "chunks.jsonl"

SOURCES_FILE = KB_DIR / "sources_registry.csv"


# ==========================================
# 6. Configuration Validation
# ==========================================

def validate_config():

    required_paths = [
        KB_DIR,
        CHUNKS_FILE,
        SOURCES_FILE,
        VECTOR_STORE_DIR
    ]

    for path in required_paths:

        if not path.exists():
            raise FileNotFoundError(
                f"Required path does not exist: {path}"
            )

    print("Configuration loaded successfully!")

    print(f"Project: {APP_NAME}")
    print(f"Version: {APP_VERSION}")
    print(f"Knowledge Base: {KB_DIR}")
    print(f"Vector Store: {VECTOR_STORE_DIR}")

    if GEMINI_API_KEY:
        print("Gemini API Key: Configured")
    else:
        print("Gemini API Key: Not configured yet")