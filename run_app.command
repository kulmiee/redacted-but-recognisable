#!/bin/bash
# Double-click to start the working system's user interface (docs/running_the_system.md). It opens http://localhost:8501. Close this window to stop it.
# For Mode 4, start `ollama serve` in another Terminal window first.
cd "$(dirname "$0")"
export HF_HUB_OFFLINE=1      # the search model is already on the laptop; do not check the internet for it
.venv/bin/streamlit run app/main.py
