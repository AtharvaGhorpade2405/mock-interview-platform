# AI Mock Interview Platform 🎤🤖

A voice-first, real-time AI interview platform that simulates a human interviewer using **FastAPI**, **Groq (Llama 3)**, **Edge-TTS**, and **Voice Activity Detection (VAD)**.

---

## 📋 Prerequisites

Before you begin, ensure you have the following installed:

1.  **Python 3.10** or higher.
2.  **uv** (An extremely fast Python package manager).
3.  **A Groq API Key** (Get one for free at [console.groq.com](https://console.groq.com)).
4.  **System Audio Libraries** (Required for microphone access):
    * **Mac:** `brew install portaudio`
    * **Linux (Ubuntu/Debian):** `sudo apt-get install libportaudio2`
    * **Windows:** usually pre-installed, or handled by Python wheels.

---

## 🛠️ Installation

### 1. Install `uv` (if not installed)

### 2. Running the project
1. Create a virtual environment \
`uv venv`

2. Activate the virtual environment:

* Windows: `source .venv\Scripts\activate` (or select interpreter manually)

* macOS/Linux: `source .venv/bin/activate`  

3. Install dependencies
`uv sync`

4. Run: `uvicorn app.main:app --reload` (make sure that you've set the GROQ_API_KEY in a .env in the root directory)

5. In a separate terminal, run: `uv run client.py`