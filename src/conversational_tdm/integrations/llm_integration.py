import os
from typing import Optional
try:
    # optional runtime dependency
    from dotenv import load_dotenv  # type: ignore
except Exception:
    # no-op fallback so the module can run without python-dotenv installed
    def load_dotenv() -> None:  # type: ignore
        return None

# Optional: use Ollama via LangChain
try:
    from langchain_community.llms import Ollama
except Exception:
    Ollama = None  # runtime fallback

class LLMWrapper:
    """Uses Ollama if available; else falls back to a rule-based stub."""

    def __init__(self):
        load_dotenv()
        self.model: str = os.getenv("OLLAMA_MODEL", "llama3")
        self.base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.client = None
        if Ollama is not None:
            try:
                self.client = Ollama(
                    model=self.model,
                    base_url=self.base_url,
                    temperature=0
                )
                # Test connection
                self.client.invoke("test")
            except Exception as e:
                print(f"Warning: Could not initialize Ollama ({e}). Using stub LLM.")

    def generate(self, prompt: str) -> str:
        if self.client:
            # Real call
            resp = self.client.invoke(prompt)
            return getattr(resp, "content", str(resp))
        # Stub (simple deterministic behavior for PoC)
        # Make the stub a bit friendlier: if prompt contains 'Question:' return a short answer
        if "Question:" in prompt:
            return "• This is a short, helpful answer based on the embedded KB."
        return f"[STUB-LLM] {prompt[:500]}"
