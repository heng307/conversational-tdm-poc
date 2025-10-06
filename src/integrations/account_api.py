"""FastAPI implementation for account-related operations."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime, date

from src.integrations.account_store import AccountStore

app = FastAPI()
store = AccountStore()

class AccountRequest(BaseModel):
    name: str
    email: str
    product_type: str  # "venture_x" or "360_checking"
    address: Optional[str] = None
    ssn_last4: Optional[str] = None  # Last 4 digits only for demo
    dob: Optional[date] = None
    account_type: Optional[str] = "Personal"  # "Personal" or "Business"

class AccountResponse(BaseModel):
    status: str = Field(description="API response status (success/error)")
    account_id: str
    product_type: str
    name: str
    email: str
    account_type: str
    line_of_business: str
    created_at: str
    next_steps: List[str]
    digital_access: Dict[str, bool]
    account_status: str = Field(description="Account status (active/inactive)")
    ssn_last4: Optional[str] = None
    dob: Optional[date] = None
    address: Optional[str] = None

@app.post("/api/v1/accounts/create")
async def create_account(data: AccountRequest) -> AccountResponse:
    """Create a new account."""
    account = store.create_account(data.dict())
    
    # Product-specific next steps
    next_steps = []
    if data.product_type == "venture_x":
        next_steps = [
            "Verify email address",
            "Set up online banking",
            "Download mobile app",
            "Expect physical card in 5-7 business days"
        ]
    else:  # 360_checking
        next_steps = [
            "Verify email address",
            "Set up online banking",
            "Download mobile app",
            "Activate debit card when it arrives"
        ]
    
    return AccountResponse(
        status="success",
        **account,
        next_steps=next_steps
    )

@app.get("/api/v1/accounts")
async def list_accounts() -> List[AccountResponse]:
    """List all accounts."""
    return store.list_accounts()