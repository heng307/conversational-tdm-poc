"""Intent classification for agent queries."""
from typing import Dict, Union
import re


def _get_intent_patterns() -> Dict[str, list]:
    """Get regex patterns for different intents."""
    return {
        "cost": [
            r"(?:年费|利率|apr|annual.*fee|cost)",
            r"(?:多少钱|how.*much)",
            r"(?:charge|价格)",
        ],
        "benefits": [
            r"(?:福利|benefit|feature|reward|权益)",
            r"(?:什么|what.*(?:include|offer))",
            r"(?:tell.*about)",
            r"(?:包含|include)",
        ],
        "comparison": [
            r"(?:compare|比较)",
            r"(?:better|更好)",
            r"(?:vs|or|还是|哪个)",
            r"(?:difference|区别)",
        ],
        "eligibility": [
            r"(?:eligib|requirement|condition|条件)",
            r"(?:qualify|资格)",
            r"(?:can.*(?:get|approved))",
            r"(?:需要|才能申请)",
            r"(?:申请.*条件)",
        ],
        "apply_steps": [
            r"(?:how.*apply|申请步骤|怎么.*(?:申请|办理))",
            r"(?:process|流程|步骤)",
            r"(?:submit|提交|apply)",
            r"(?:申请.*(?:process|流程|步骤))",
        ],
    }


def _score_patterns(query: str, patterns: list) -> float:
    """Score how well a query matches a set of patterns."""
    query = query.lower()
    score = 0
    for pattern in patterns:
        if re.search(pattern, query, re.IGNORECASE):
            # Prioritize matches at the start of the query
            if re.search(f"^.*{pattern}", query, re.IGNORECASE):
                score += 1.5
            else:
                score += 1
    return score / (len(patterns) * 1.5) if patterns else 0


def classify_intent(query: str, return_scores: bool = False) -> Union[str, Dict[str, Union[str, float]]]:
    """Classify query intent using rule-based patterns.
    
    Args:
        query: The user's query string
        return_scores: Whether to return confidence scores
    
    Returns:
        Either intent string or dict with intent and confidence
    """
    patterns = _get_intent_patterns()
    scores = {
        intent: _score_patterns(query, pats)
        for intent, pats in patterns.items()
    }
    
    # Get highest scoring intent
    max_score = max(scores.values())
    if max_score == 0:
        # No clear pattern match
        intent = "general"
        confidence = 0.0
    else:
        intent = max(scores.items(), key=lambda x: x[1])[0]
        confidence = max_score

    if return_scores:
        return {
            "intent": intent,
            "confidence": confidence,
            "scores": scores,
        }
    
    return intent