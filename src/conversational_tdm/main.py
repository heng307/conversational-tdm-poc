from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional
from loguru import logger

# Optional: nicer console output
try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich import box
except ImportError:  # pragma: no cover
    Console = None  # type: ignore

# Optional: better REPL input
try:
    from prompt_toolkit import prompt
    from prompt_toolkit.history import InMemoryHistory
except ImportError:  # pragma: no cover
    prompt = None  # type: ignore

# --- Project imports ---
from agent.core.config import get_settings
from .integrations.tdm_client import TDMClient
from .integrations.llm_integration import LLMWrapper
from .agent import Agent


# -----------------------------
# Models & Utilities
# -----------------------------
@dataclass
class CheckResult:
    name: str
    ok: bool
    details: Dict[str, Any]
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ConversationMemory:
    """Very small sliding-window memory for multi-turn context."""

    def __init__(self, max_turns: int = 8) -> None:
        self.max_turns = max_turns
        self._events: List[Dict[str, str]] = []

    def add(self, role: str, content: str) -> None:
        self._events.append({"role": role, "content": content})
        if len(self._events) > self.max_turns:
            self._events = self._events[-self.max_turns:]

    def as_messages(self) -> List[Dict[str, str]]:
        return list(self._events)

    def last_product_mention(self) -> Optional[str]:
        # VERY naive heuristic: find last capitalized token that looks like a product name
        import re

        for ev in reversed(self._events):
            m = re.findall(r"([A-Z][\w-]{2,}(?:\s+[A-Z][\w-]{2,})*)", ev["content"])  # e.g., Venture X
            if m:
                return m[-1]
        return None


# -----------------------------
# Verification Routines
# -----------------------------
def verify_tdm_client() -> CheckResult:
    settings = get_settings()
    try:
        tdm = TDMClient(api_key="dummy_tdm_key")  # TODO: inject from settings
        status = tdm.get_environment_status(env_name=getattr(settings, "env", "UAT-3"))
        logger.info("TDM status: {}", status)
        return CheckResult(name="tdm_client", ok=True, details={"status": status})
    except Exception as e:
        logger.exception("TDM verification failed")
        return CheckResult(name="tdm_client", ok=False, details={}, error=str(e))


def verify_llm_client() -> CheckResult:
    try:
        llm = LLMWrapper()
        response = llm.generate("Say 'Hello from the PoC' in one short sentence.")
        logger.info("LLM sanity: {}", response)
        return CheckResult(name="llm_client", ok=True, details={"sample": response})
    except Exception as e:
        logger.exception("LLM verification failed")
        return CheckResult(name="llm_client", ok=False, details={}, error=str(e))


def run_verification() -> Dict[str, Any]:
    logger.info("Starting Phase 1 Verification …")
    checks = [verify_tdm_client(), verify_llm_client()]
    summary = {
        "ok": all(c.ok for c in checks),
        "checks": [c.to_dict() for c in checks],
    }
    if Console:
        _render_verification(summary)
    else:
        print(summary)
    return summary


def _render_verification(summary: Dict[str, Any]) -> None:
    console = Console()
    table = Table(title="Phase 1 Verification", box=box.SIMPLE_HEAVY)
    table.add_column("Component", style="bold")
    table.add_column("OK", justify="center")
    table.add_column("Details")

    for c in summary["checks"]:
        table.add_row(
            c["name"],
            "✅" if c["ok"] else "❌",
            str(c["details"] if c["ok"] else c.get("error")),
        )

    console.print(table)


# -----------------------------
# Agent Orchestration
# -----------------------------
def process_query(agent: Agent, memory: ConversationMemory, query: str) -> str:
    """Main pipeline for each user query.
    - Attaches short-term memory
    - Performs naive pronoun resolution for product mentions
    - Delegates to Agent and returns rendered text
    """
    # Minimal pronoun resolution example
    if any(tok in query.lower() for tok in ["它", "it", "that card", "that account"]):
        last = memory.last_product_mention()
        if last:
            query = f"(refers to: {last}) " + query

    response = agent.handle(query=query, context=memory.as_messages())
    if isinstance(response, dict):
        response = response.get("answer", str(response))

    # Update memory
    memory.add("user", query)
    memory.add("assistant", response)

    return response


# -----------------------------
# REPL
# -----------------------------
def repl() -> None:
    settings = get_settings()
    logger.info("Environment: {}", settings.env)

    # Run verification once at startup
    ver = run_verification()
    if not ver["ok"]:
        logger.warning("Verification not fully OK. Continuing for PoC purposes…")

    # Instantiate Agent
    agent = Agent()
    memory = ConversationMemory(max_turns=10)

    console = Console() if Console else None

    banner = "Type ':q' to quit. Try: 'What is Venture X?' or 'Create a 360 checking account'."
    if console:
        console.print(Panel(banner, title="Agent REPL", border_style="cyan"))
    else:
        print(banner)

    history = InMemoryHistory() if prompt else None

    while True:
        try:
            if prompt:
                user_in = prompt("you> ", history=history)  # type: ignore
            else:
                user_in = input("you> ")
        except (KeyboardInterrupt, EOFError):
            break

        if not user_in:
            continue
        if user_in.strip() in {":q", ":quit", ":exit"}:
            break
        if user_in.strip() in {":help", ":h"}:
            help_msg = "\n:q to quit, :help for help. Example: 'Compare Venture X and Platinum annual fees'.\n"
            if console:
                console.print(Panel(help_msg, title="Help", border_style="green"))
            else:
                print(help_msg)
            continue

        try:
            answer = process_query(agent, memory, user_in)

            if console:
                console.print(Panel(answer, title="Agent", border_style="magenta"))
            else:
                print(f"[Agent]> {answer}\n")
        except Exception as e:
            logger.exception("Error processing query")
            error_msg = f"Sorry, I encountered an error: {str(e)}"
            if console:
                console.print(Panel(error_msg, title="Error", border_style="red"))
            else:
                print(f"[System]> {error_msg}\n")

    print("Goodbye! Have a great day!")


# -----------------------------
# Entrypoint
# -----------------------------
if __name__ == "__main__":
    # Basic log formatting
    logger.remove()
    logger.add(
        lambda msg: print(msg, end=""),
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{message}</cyan>\n",
        level="INFO",
    )
    repl()
