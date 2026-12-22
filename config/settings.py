import os
from dotenv import load_dotenv
load_dotenv()
OLLAMA = os.getenv("OLLAMA_URL", "http://localhost:11434")
LLM = os.getenv("LLM_MODEL", "llama3.2:1b")
EMBED = os.getenv("EMBED_MODEL", "nomic-embed-text")
GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-nano-banana-2.1")
MIN_COVERAGE = 0.4
