"""Tests for agent intent classification."""
from typing import Dict

import pytest

from src.agent.query_understanding import classify_intent

test_cases = [
    # Cost related queries
    ("venture x 年费多少", "cost"),
    ("What is the annual fee for Venture X?", "cost"),
    ("how much does Venture X cost?", "cost"),
    ("Venture X的利率是多少?", "cost"),
    ("What's the APR on the Venture X?", "cost"),
    
    # Benefits/Features queries
    ("Venture X有什么福利？", "benefits"),
    ("What benefits come with Venture X?", "benefits"),
    ("Can you tell me about Venture X features?", "benefits"),
    ("Venture X都包含什么？", "benefits"),
    
    # Comparison queries
    ("Venture X和Platinum比较", "comparison"),
    ("Compare Venture X and Platinum", "comparison"),
    ("哪个更好，Venture X还是Platinum？", "comparison"),
    ("What's better, Venture X or Platinum?", "comparison"),
    
    # Eligibility queries
    ("我怎样才能申请Venture X？", "eligibility"),
    ("What are the requirements for Venture X?", "eligibility"),
    ("Can I apply for Venture X?", "eligibility"),
    ("申请Venture X需要什么条件？", "eligibility"),
    
    # Application process queries
    ("How do I apply for Venture X?", "apply_steps"),
    ("我要怎么办理Venture X？", "apply_steps"),
    ("What's the application process for Venture X?", "apply_steps"),
    ("申请步骤是什么？", "apply_steps"),
]


@pytest.mark.parametrize("query,expected_intent", test_cases)
def test_intent_classification(query: str, expected_intent: str):
    """Test that queries are correctly classified into intents."""
    intent, _, _ = classify_intent(query, return_scores=False)
    assert intent == expected_intent


def test_intent_confidence():
    """Test that intent classification returns confidence scores."""
    result = classify_intent("What is the annual fee for Venture X?", return_scores=True)
    assert isinstance(result, Dict)
    assert "intent" in result
    assert "confidence" in result
    assert result["intent"] == "cost"
    assert 0 <= result["confidence"] <= 1