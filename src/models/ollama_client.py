from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaLLM
from langchain_ollama import OllamaEmbeddings
import os

class OllamaClient:
    def __init__(self, base_url: str = "http://localhost:11434", model_name: str = "llama2"):
        """
        Initialize Ollama client for local server.
        
        Args:
            base_url: Base URL for Ollama server (default: http://localhost:11434)
            model_name: Name of the model to use
        """
        self.client = OllamaLLM(
            base_url=base_url,
            model=model_name,
            temperature=0.7,
            top_k=40,
            top_p=0.9,
            repeat_penalty=1.1
        )
        
    def check_connection(self) -> bool:
        """Check if Ollama server is running and accessible."""
        try:
            response = self.client.invoke("test")
            return True
        except Exception:
            return False

    def generate(self, prompt: str, **kwargs) -> str:
        """
        Generate text using Ollama's generate endpoint.
        
        Args:
            prompt: Input prompt
            **kwargs: Additional parameters (temperature, top_k, etc.)
        
        Returns:
            Generated text response
        """
        if not self.check_connection():
            raise ConnectionError(
                "Cannot connect to Ollama server. Please ensure:\n"
                "1. Ollama is running (run 'ollama serve')\n"
                "2. llama3 model is installed (run 'ollama pull llama3')\n"
                f"3. Server is accessible"
            )
            
        # Update client with any provided kwargs
        if kwargs:
            self.client = OllamaLLM(
                base_url=self.client.base_url,
                model=self.client.model,
                **kwargs
            )
        
        try:
            response = self.client.invoke(prompt)
            
            # Clean up the response
            text = response
            # Remove any system prompts that might have leaked
            if "You are a helpful" in text and "\n" in text:
                text = text.split("\n", 1)[1]
            return text.strip()
            
        except Exception as e:
            raise RuntimeError(f"Error generating response: {str(e)}")