"""Simple data store for banking operations."""

import json
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import uuid

class AccountStore:
    def __init__(self, store_path: str = "src/data/accounts"):
        self.store_path = Path(store_path)
        self.store_path.mkdir(parents=True, exist_ok=True)
        self.accounts_file = self.store_path / "accounts.json"
        self._ensure_store_exists()
    
    def _ensure_store_exists(self):
        """Initialize store if it doesn't exist."""
        if not self.accounts_file.exists():
            self.accounts_file.write_text('{"accounts": []}')
    
    def _load_accounts(self) -> Dict:
        """Load accounts from JSON file."""
        return json.loads(self.accounts_file.read_text())
    
    def _save_accounts(self, data: Dict):
        """Save accounts to JSON file."""
        self.accounts_file.write_text(json.dumps(data, indent=2))
    
    def create_account(self, account_data: Dict) -> Dict:
        """
        Create a new account record.
        
        Args:
            account_data: Dictionary containing account details
                Required fields:
                - name: Customer name
                - email: Customer email
                - product_type: "venture_x" or "360_checking"
                
                Optional fields:
                - ssn_last4: Last 4 digits of SSN
                - dob: Date of birth
                - address: Customer address
                - account_type: Personal or Business
        """
        # Load existing accounts
        data = self._load_accounts()
        
        # Generate unique account ID based on product type
        prefix = "VX" if account_data["product_type"] == "venture_x" else "CH"
        account_id = f"{prefix}{uuid.uuid4().hex[:8].upper()}"
        
        # Enhance account data
        full_account = {
            **account_data,
            "account_id": account_id,
            "created_at": datetime.now().isoformat(),
            "account_status": "active",  # Changed from status to account_status
            "account_type": account_data.get("account_type", "Personal"),
            "line_of_business": "Card" if "venture_x" in account_data["product_type"] else "Banking",
            "digital_access": {
                "online_banking": True,
                "mobile_app": True
            }
        }
        
        # Add to accounts list
        data["accounts"].append(full_account)
        
        # Save updated data
        self._save_accounts(data)
        
        return full_account
    
    def get_account(self, account_id: str) -> Optional[Dict]:
        """Get account by ID."""
        data = self._load_accounts()
        for account in data["accounts"]:
            if account["account_id"] == account_id:
                return account
        return None
    
    def list_accounts(self) -> List[Dict]:
        """List all accounts."""
        data = self._load_accounts()
        return data["accounts"]
    
    def delete_account(self, account_id: str) -> bool:
        """Delete account by ID."""
        data = self._load_accounts()
        initial_count = len(data["accounts"])
        
        data["accounts"] = [
            acc for acc in data["accounts"] 
            if acc["account_id"] != account_id
        ]
        
        if len(data["accounts"]) < initial_count:
            self._save_accounts(data)
            return True
            
        return False