from typing import Dict, Any, Optional, Tuple

EXPLAIN_KEYWORDS = ("what is", "what's", "meaning", "explain")
CREATE_KEYWORDS = ("create", "open", "apply", "sign up")

PRODUCT_ALIASES = {
    "venture x": "venture_x",
    "venturex": "venture_x",
    "venture": "venture_x",  # lenient for PoC
    "360": "360_checking",
    "360 checking": "360_checking",
    "checking": "360_checking",
}


def detect_intent(user_text: str) -> Tuple[str, Optional[str]]:
    t = user_text.lower()

    # product extraction (naive)
    product: Optional[str] = None
    for k, v in PRODUCT_ALIASES.items():
        if k in t:
            product = v
            break

    if any(k in t for k in EXPLAIN_KEYWORDS):
        return ("explain", product)
    if any(k in t for k in CREATE_KEYWORDS):
        return ("create", product)
    return ("unknown", product)


def build_applicant_stub() -> Dict[str, Any]:
    return {
        "first_name": "Alex",
        "last_name": "Rivers",
        "email": "alex.rivers@example.com",
        "ssn_last4": "1234",  # Do not use real PII in a PoC
    }
