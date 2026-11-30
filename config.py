# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""All project settings in one place. Secrets come from .env (never committed)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

# folders
DATA_DIR = ROOT / "data"
CACHE_DIR = ROOT / "cache" / "cloud"      # one JSON file per paid response
LOG_DIR = ROOT / "logs" / "traffic"       # everything sent to the cloud
SPEND_FILE = ROOT / "logs" / "spend.csv"
CHROMA_DIR = ROOT / "chroma_db"

# local retrieval
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
PASSAGE_LINES = 4    # lines per passage
TOP_K = 3            # passages retrieved per question

# local LLM (Mode 4 minimiser, runs on the laptop through Ollama; start it with `ollama serve`)
OLLAMA_URL = "http://localhost:11434"
OLLAMA_MODEL = "qwen2.5:7b"   # chosen over qwen2.5:3b on 2026-11-13 (project plan step 5.6): docs/mode4_model_comparison.md

# cloud LLM
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "fake")   # "deepseek", or "fake" for free offline tests
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-v4-pro")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
LLM_EFFORT = os.getenv("LLM_EFFORT", "low")    # answers are short facts, so low effort keeps cost down
ATTACKER_EFFORT = "medium"   # a weak attacker would understate leakage; fixed before the pilot
MAX_OUTPUT_TOKENS = 16000    # thinking tokens count toward this, so a low cap cuts replies off

# budget
BUDGET_GBP = float(os.getenv("BUDGET_GBP", "50"))   # PDD limit is £50; .env can set a lower cap
GBP_PER_USD = 0.75   # check the rate before the full run
# US$ per million tokens (input, output): DeepSeek peak cache-miss prices, checked 2026-10-08.
# Off-peak is half price, so budgeting at peak keeps the estimate on the safe side.
PRICES_USD_PER_MTOK = {
    "deepseek-v4-pro": (1.32, 3.96),
    "deepseek-flash": (0.30, 1.20),
    "fake": (0.0, 0.0),
}
