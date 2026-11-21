import os, sys
from pathlib import Path

os.environ.setdefault("GEMINI_API_KEY", "test-key-not-real")   # lets app.retriever import offline
os.environ.setdefault("GROQ_API_KEY", "test-key-not-real")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
