from typing import Dict
from .nlp import detect_intent, build_applicant_stub
from .integrations.rag_store import retrieve_faq
from .integrations.llm_integration import LLMWrapper
from .tasks.create_account import CreateAccountTask, AccountRequest

class Agent:
    def __init__(self):
        self.llm = LLMWrapper()
        self.create_task = CreateAccountTask()

    def handle(self, user_text: str) -> Dict[str, str]:
        intent, product = detect_intent(user_text)

        if intent == "explain":
            # RAG retrieval + LLM phrasing
            context = "\n\n".join(retrieve_faq(user_text))
            prompt = (
                "You are a helpful banking assistant. Using the context below, "
                "briefly answer the user's question in 3–5 bullet points.\n\n"
                f"Context:\n{context}\n\n"
                f"Question: {user_text}\nAnswer:"
            )
            answer = self.llm.generate(prompt)
            return {"type": "explanation", "answer": answer}

        if intent == "create":
            if not product:
                return {"type": "error", "answer": "Which product should I create? (Venture X or 360 Checking)"}
            req = AccountRequest(product=product, applicant=build_applicant_stub())
            res = self.create_task.run(req)
            if res.success:
                return {
                    "type": "created",
                    "answer": f"Created {res.product} account with id {res.account_id}.",
                }
            return {"type": "error", "answer": f"Failed to create: {res.notes}"}

        # Fallback: educate + ask clarifier
        context = "\n\n".join(retrieve_faq("create account via sdk"))
        prompt = (
            "User intent unclear. Summarize how the assistant can help, based on the context, "
            "and ask one short follow-up question.\n\n"
            f"Context:\n{context}\n\nUser: {user_text}\nAssistant:"
        )
        answer = self.llm.generate(prompt)
        return {"type": "unknown", "answer": answer}
