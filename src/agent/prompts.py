"""Prompt templates for the RAG agent."""

TASK_PROMPT_TEMPLATE = """You are a helpful banking assistant. Using the context below, help the user with their query.

Context:
{context}

User Query: {query}

Assistant Response:"""

TASK_CREATION_TEMPLATE = """You are a banking automation assistant. Using the context below, help create the requested account.

Context:
{context}

User Request: {query}

Action Steps:"""