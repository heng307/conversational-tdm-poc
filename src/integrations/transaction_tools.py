"""Tools for managing bank transactions."""

import uuid
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path
import json
import requests
from pydantic import BaseModel, Field

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TransactionRequest(BaseModel):
    """Model for transaction requests."""
    account_id: str
    amount: float
    merchant: str
    timestamp: datetime
    description: Optional[str] = None

class TransactionResponse(BaseModel):
    """Model for transaction responses."""
    transaction_id: str
    account_id: str
    amount: float
    merchant: str
    timestamp: datetime
    description: Optional[str] = None
    status: str = "pending"
    posted_at: datetime = Field(default_factory=datetime.utcnow)

class TransactionTools:
    """Tools for managing bank transactions."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
        # Get absolute path to the data directory
        root_dir = Path(__file__).parent.parent.parent  # Go up to project root
        self.data_file = root_dir / "src" / "data" / "accounts" / "accounts.json"
        
        logger.info(f"TransactionTools initialized with data file at: {self.data_file}")
        logger.info(f"File exists: {self.data_file.exists()}")
        logger.info(f"Parent directory exists: {self.data_file.parent.exists()}")
        logger.info(f"File permissions: {oct(self.data_file.stat().st_mode)[-3:] if self.data_file.exists() else 'N/A'}")
        
        # Initialize file if it doesn't exist
        if not self.data_file.parent.exists():
            logger.info(f"Creating directory: {self.data_file.parent}")
            self.data_file.parent.mkdir(parents=True)
            
        if not self.data_file.exists():
            logger.info("Creating new accounts.json file")
            with open(self.data_file, 'w') as f:
                json.dump({"accounts": [], "transactions": []}, f, indent=2)
            logger.info(f"File created with permissions: {oct(self.data_file.stat().st_mode)[-3:]}")
        
        # Test file is writable
        try:
            with open(self.data_file, 'r+') as f:
                logger.info("Successfully opened file for reading and writing")
        except Exception as e:
            logger.error(f"File access test failed: {str(e)}")
        
    def post_transaction(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Post a new transaction.
        
        Args:
            params: Dictionary containing transaction parameters
                - account_id: The account to charge
                - amount: Transaction amount
                - merchant: Merchant name
                - timestamp: Transaction timestamp
                - description: (Optional) Transaction description
        
        Returns:
            Transaction details including generated ID
        """
        try:
            # Validate parameters
            try:
                # Convert timestamp string to datetime if needed
                if isinstance(params.get('timestamp'), str):
                    params['timestamp'] = datetime.fromisoformat(params['timestamp'].replace('Z', '+00:00'))
                
                request = TransactionRequest(**params)
            except Exception as e:
                logger.error(f"Parameter validation failed: {str(e)}")
                return {
                    "status": "error",
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid transaction parameters",
                    "details": str(e)
                }

            # Load current data
            if not self.data_file.exists():
                return {
                    "status": "error",
                    "code": "DATA_ERROR",
                    "message": "Account data file not found"
                }
                
            with open(self.data_file) as f:
                data = json.load(f)
            
            # Verify account exists
            if not any(acc.get('account_id') == request.account_id for acc in data['accounts']):
                return {
                    "status": "error",
                    "code": "ACCOUNT_NOT_FOUND",
                    "message": f"Account {request.account_id} not found"
                }

            # Create transaction
            transaction = TransactionResponse(
                transaction_id=f"TXN{uuid.uuid4().hex[:8].upper()}",
                account_id=request.account_id,
                amount=request.amount,
                merchant=request.merchant,
                timestamp=request.timestamp,
                description=request.description,
                status="completed",
                posted_at=datetime.utcnow()
            )

            # Convert to dict for API request
            txn_dict = transaction.dict()
            # Convert datetime objects to ISO strings
            txn_dict['timestamp'] = txn_dict['timestamp'].isoformat()
            txn_dict['posted_at'] = txn_dict['posted_at'].isoformat()

            # Call transaction API
            print(f"\n🔌 Calling Transaction API: POST /api/v1/transactions/post")
            print(f"Request: {json.dumps(txn_dict, indent=2)}")
            
            try:
                response = requests.post(
                    f"{self.base_url}/api/v1/transactions/post",
                    json=txn_dict,
                    timeout=10
                )
                response.raise_for_status()
                api_result = response.json()
                print(f"Response: {json.dumps(api_result, indent=2)}")
            except Exception as e:
                print(f"Note: API call failed (expected in POC), continuing with local storage")
                logger.info(f"API call failed (expected): {str(e)}")
                api_result = None

            # Add to transactions list in accounts.json
            if 'transactions' not in data:
                data['transactions'] = []
            data['transactions'].append(txn_dict)

            # Update account balance
            for account in data['accounts']:
                if account.get('account_id') == request.account_id:
                    if 'balance' not in account:
                        account['balance'] = 0.0
                    account['balance'] -= transaction.amount  # Debit the account
                    break
            
            # Save updated data
            try:
                logger.info(f"Attempting to save transaction to {self.data_file}")
                logger.info(f"Current data: {json.dumps(data, indent=2)}")
                
                # Try to write to a temporary file first
                temp_file = self.data_file.with_suffix('.tmp')
                with open(temp_file, 'w') as f:
                    json.dump(data, f, indent=2)
                logger.info("Successfully wrote to temporary file")
                
                # Now rename the temporary file to the actual file
                temp_file.replace(self.data_file)
                logger.info("Successfully renamed temporary file to accounts.json")
                
                # Verify the write
                with open(self.data_file, 'r') as f:
                    verify_data = json.load(f)
                    if len(verify_data['transactions']) == len(data['transactions']):
                        logger.info("Data verification successful")
                    else:
                        logger.error("Data verification failed - transaction count mismatch")
                        
                print(f"\n💾 Updated accounts.json - Balance: ${data['accounts'][0]['balance']:.2f}")
                
            except Exception as e:
                logger.error(f"Error saving data: {str(e)}")
                logger.error(f"File location: {self.data_file}")
                logger.error(f"Current working directory: {Path.cwd()}")
                return {
                    "status": "error",
                    "code": "SAVE_ERROR",
                    "message": f"Failed to save transaction data: {str(e)}"
                }

            # Format response
            formatted_response = f"""Transaction Posted Successfully:

**Transaction Details**
* ID: {transaction.transaction_id}
* Amount: ${transaction.amount:.2f}
* Merchant: {transaction.merchant}
* Date: {transaction.timestamp.strftime('%B %d, %Y at %I:%M %p')}
* Status: {transaction.status.title()}

**Account Info**
* Account ID: {transaction.account_id}"""

            if transaction.description:
                formatted_response += f"\n* Description: {transaction.description}"

            return {
                "status": "success",
                "transaction": txn_dict,
                "formatted_response": formatted_response
            }
            
        except Exception as e:
            logger.error(f"Error posting transaction: {str(e)}")
            return {
                "status": "error",
                "code": "INTERNAL_ERROR",
                "message": "An error occurred while posting the transaction"
            }
            
    def list_transactions(self, account_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List transactions, optionally filtered by account."""
        try:
            if not self.data_file.exists():
                return []
                
            with open(self.data_file) as f:
                data = json.load(f)
                
            transactions = data.get('transactions', [])
            
            if account_id:
                transactions = [t for t in transactions if t['account_id'] == account_id]
                
            return transactions
        except Exception as e:
            logger.error(f"Error listing transactions: {str(e)}")
            return []