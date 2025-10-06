from typing import Dict, List

# Super-small embedded KB. In a real system, swap with vector DB.
KB: Dict[str, str] = {
    "venture x": (
        "Venture X is a premium travel rewards credit card from Capital One. "
        "Key ideas: international acceptance, lounge access (via partners), and points on purchases."
    ),
    "360 checking": (
        "360 Checking is Capital One's online checking account. "
        "Key ideas: no monthly fees, early paycheck (eligibility), Zelle support, and mobile app controls."
    ),
    "create account via sdk": (
        "To create accounts programmatically, call the Create Account task with the product type (e.g., 'venture_x' or '360_checking') and the applicant profile."
    ),
}

def retrieve_faq(query: str, k: int = 2) -> List[str]:
    q = query.lower()
    # naive keyword matching (keeps PoC simple)
    hits: List[str] = []
    for key, value in KB.items():
        if key in q:
            hits.append(value)
    # fallback: return a couple of generic entries
    if not hits:
        hits = list(KB.values())[:k]
    return hits[:k]
