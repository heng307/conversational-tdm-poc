from typing import Dict, List, Any, Optional
from pathlib import Path

from typing import Dict, List, Any, Optional
from pathlib import Path

from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaEmbeddings
from langchain.schema import Document

class VectorStore:
    def __init__(self, store: Optional[FAISS] = None, embeddings: Optional[OllamaEmbeddings] = None):
        """Initialize vector store with optional existing FAISS store."""
        self.embeddings = embeddings
        self.store = store
        
    @classmethod
    def create_from_documents(
        cls,
        documents: List[Document],
        model_name: str = "llama3",
        persist_directory: Optional[str] = None
    ) -> "VectorStore":
        """Create a new vector store from documents."""
        embeddings = OllamaEmbeddings(model=model_name)
        
        # Create FAISS store
        store = FAISS.from_documents(documents, embeddings)
        
        # Persist if directory specified
        if persist_directory:
            Path(persist_directory).mkdir(parents=True, exist_ok=True)
            store.save_local(persist_directory)
            
        return cls(store=store, embeddings=embeddings)
    
    @classmethod
    def load(cls, persist_directory: str, model_name: str = "llama3") -> "VectorStore":
        """Load an existing vector store from disk."""
        embeddings = OllamaEmbeddings(model=model_name)
        store = FAISS.load_local(persist_directory, embeddings)
        return cls(store=store, embeddings=embeddings)
    
    def add_documents(self, documents: List[Document]) -> None:
        """Add new documents to the vector store."""
        if not self.store:
            self.store = FAISS.from_documents(documents, self.embeddings)
        else:
            self.store.add_documents(documents)
            
    def get_relevant_documents(self, query: str, k: int = 5) -> List[Document]:
        """Get relevant documents for a query."""
        if not self.store:
            raise ValueError("Vector store not initialized")
        return self.store.similarity_search(query, k=k)
        
    def similarity_search(self, query: str, k: int = 5) -> List[Document]:
        """Direct similarity search in vector store."""
        if not self.store:
            raise ValueError("Vector store not initialized")
        return self.store.similarity_search(query, k=k)