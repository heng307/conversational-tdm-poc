"""Simple test cases for the RAG agent."""

import unittest
from pathlib import Path
import sys

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.agent.enhanced_rag_agent import EnhancedRagAgent

class TestRagAgent(unittest.TestCase):
    def setUp(self):
        self.agent = EnhancedRagAgent()
        
    def test_basic_query(self):
        """Test basic query about Venture X."""
        result = self.agent.query("What is Venture X?")
        self.assertIn("type", result)
        self.assertIn("response", result)
        self.assertIn("intent", result)
        
    def test_context_retrieval(self):
        """Test that context is retrieved and included."""
        result = self.agent.query("Tell me about 360 checking")
        self.assertIn("retrieved_docs", result)
        self.assertTrue(len(result["retrieved_docs"]) > 0 if result["type"] == "rag_response" else True)

if __name__ == "__main__":
    unittest.main()