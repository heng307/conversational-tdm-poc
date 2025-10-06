from dataclasses import dataclass
from typing import Dict, Any

SUPPORTED_PRODUCTS = {"venture_x", "360_checking"}

@dataclass
class AccountRequest:
    product: str
    applicant: Dict[str, Any]

@dataclass
class AccountResult:
    success: bool
    account_id: str
    product: str
    notes: str

class CreateAccountTask:
    def run(self, req: AccountRequest) -> AccountResult:
        if req.product not in SUPPORTED_PRODUCTS:
            return AccountResult(False, "", req.product, "Unsupported product")
        # Pretend we called an SDK and got back an ID
        fake_id = (
            ("VXT-" if req.product == "venture_x" else "360-" ) + str(abs(hash(str(req))) % 10_000)
        )
        return AccountResult(True, fake_id, req.product, "Created in MOCK SDK")
