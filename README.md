Conversational TDM – Minimal PoC

A tiny end-to-end demo: customer intent → LLM (+RAG) → Create-Account task (mock TDM).

Quickstart

1. Create venv and activate

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install deps

```bash
pip install -r requirements.txt
```

3. (Optional) Copy `.env.example` to `.env` and add `OPENAI_API_KEY` to use a real LLM.

4. Run the demo

```bash
python -m src.conversational_tdm.main
```

Try queries like "What is Venture X?" or "Create 360 checking for me".
