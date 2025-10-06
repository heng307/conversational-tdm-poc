"""Tools for interacting with banking APIs."""

import traceback
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import date
import json
import requests
from pydantic import BaseModel, Field, ValidationError

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CreateAccountParams(BaseModel):
    name: str
    email: str
    product_type: str
    address: Optional[str] = None
    ssn_last4: Optional[str] = None
    dob: Optional[date] = None
    account_type: Optional[str] = "Personal"

class AccountTools:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
        # Get absolute path to the data directory
        root_dir = Path(__file__).parent.parent.parent  # Go up to project root
        self.accounts_file = root_dir / "src" / "data" / "accounts" / "accounts.json"
        
        logger.info(f"AccountTools initialized with data file at: {self.accounts_file}")
        logger.info(f"File exists: {self.accounts_file.exists()}")
        logger.info(f"Parent directory exists: {self.accounts_file.parent.exists()}")
        logger.info(f"File permissions: {oct(self.accounts_file.stat().st_mode)[-3:] if self.accounts_file.exists() else 'N/A'}")
        logger.info(f"Current working directory: {Path.cwd()}")
        
        # Initialize accounts file if it doesn't exist
        if not self.accounts_file.parent.exists():
            logger.info(f"Creating directory: {self.accounts_file.parent}")
            self.accounts_file.parent.mkdir(parents=True)
            
        if not self.accounts_file.exists():
            logger.info("Creating new accounts.json file")
            with open(self.accounts_file, 'w') as f:
                json.dump({"accounts": [], "transactions": []}, f, indent=2)
            logger.info(f"File created with permissions: {oct(self.accounts_file.stat().st_mode)[-3:]}")
            
        # Test file is writable
        try:
            with open(self.accounts_file, 'r+') as f:
                logger.info("Successfully opened file for reading and writing")
        except Exception as e:
            logger.error(f"File access test failed: {str(e)}")
        
    def _format_account_response(self, account: Dict[str, Any]) -> str:
        """Format account details into a readable response."""
        product_name = "Venture X Credit Card" if account["product_type"] == "venture_x" else "360 Checking Account"
        formatted_response = f"""Here is your new {product_name}:

**Account Details**

* Customer Name: {account['name']}
* Email: {account['email']}
* Account Type: {account['account_type']}
* Line of Business: {account['line_of_business']}
* Product: {product_name}
* Account ID: {account['account_id']}"""

        if account.get('ssn_last4'):
            formatted_response += f"\n* Social Security Number: xxx-xx-{account['ssn_last4']}"
        
        if account.get('dob'):
            formatted_response += f"\n* Date of Birth: {account['dob']}"
            
        if account.get('address'):
            formatted_response += f"\n* Address: {account['address']}"
            
        formatted_response += "\n\n**Digital Access**\n"
        for service, enabled in account.get('digital_access', {}).items():
            status = "✅ Enabled" if enabled else "❌ Disabled"
            formatted_response += f"\n* {service.replace('_', ' ').title()}: {status}"
            
        formatted_response += "\n\n**Next Steps**\n"
        for step in account.get('next_steps', []):
            formatted_response += f"\n* {step}"
            
        return formatted_response
        
    def create_account(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new account using the Account API.
        
        Args:
            params: Dictionary containing account parameters
                - name: Customer's full name
                - email: Customer's email address
                - product_type: Either "venture_x" or "360_checking"
                - address: (Optional) Customer's address
                - ssn_last4: (Optional) Last 4 digits of SSN
                - dob: (Optional) Date of birth
                - account_type: (Optional) Personal or Business
        
        Returns:
            API response containing account details
        """
        try:
            # Validate parameters
            try:
                params = CreateAccountParams(**params)
            except ValidationError as e:
                logger.error(f"Parameter validation failed: {str(e)}")
                return {
                    "status": "error",
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid account parameters",
                    "details": e.errors()
                }
                
            logger.info(f"Creating account with parameters: {params.dict(exclude_none=True)}")
            
            # Get current account data
            if not self.accounts_file.exists():
                with open(self.accounts_file, 'w') as f:
                    json.dump({"accounts": [], "transactions": []}, f, indent=2)
            
            with open(self.accounts_file) as f:
                data = json.load(f)
                
            # Generate account ID
            account_id = f"ACC{len(data['accounts']) + 1:06d}"
            
            # Create account object
            account = {
                "account_id": account_id,
                "name": params.name,
                "email": params.email,
                "product_type": params.product_type,
                "account_type": params.account_type,
                "line_of_business": "Credit Cards" if params.product_type == "venture_x" else "Consumer Banking",
                "ssn_last4": params.ssn_last4,
                "dob": str(params.dob) if params.dob else None,
                "address": params.address,
                "digital_access": {
                    "online_banking": True,
                    "mobile_app": True,
                    "paperless_statements": True
                },
                "next_steps": [
                    "Set up online banking access",
                    "Download our mobile app",
                    "Set up direct deposit" if params.product_type == "360_checking" else "Activate your card when it arrives"
                ]
            }

            # Try the API request first
            try:
                # Send account creation request to API
                request_data = params.dict(exclude_none=True)
                request_data["account_id"] = account_id  # Include generated ID in request
                
                print(f"\n🔌 Calling Account API: POST /api/v1/accounts/create")
                print(f"Request: {json.dumps(request_data, indent=2)}")
                
                response = requests.post(
                    f"{self.base_url}/api/v1/accounts/create",
                    json=request_data,
                    timeout=10
                )
                response.raise_for_status()
                api_result = response.json()
                print(f"Response: {json.dumps(api_result, indent=2)}")
                logger.info(f"Account {account_id} created via API")
                
            except (requests.exceptions.Timeout, 
                   requests.exceptions.ConnectionError,
                   requests.exceptions.HTTPError) as e:
                logger.warning(f"API request failed: {str(e)}, falling back to local simulation")
                api_result = None
            
            # Update local JSON storage regardless of API result
            try:
                # Create account in data structure
                data["accounts"].append(account)
                
                # Save to file
                print(f"\n💾 Saving new account to accounts.json")
                print(f"Account data: {json.dumps(account, indent=2)}")
                
                logger.info(f"Attempting to save account to {self.accounts_file}")
                logger.info(f"Current data: {json.dumps(data, indent=2)}")
                
                # Try to write to a temporary file first
                temp_file = self.accounts_file.with_suffix('.tmp')
                with open(temp_file, 'w') as f:
                    json.dump(data, f, indent=2)
                logger.info("Successfully wrote to temporary file")
                
                # Now rename the temporary file to the actual file
                temp_file.replace(self.accounts_file)
                logger.info("Successfully renamed temporary file to accounts.json")
                
                # Verify the write
                with open(self.accounts_file, 'r') as f:
                    verify_data = json.load(f)
                    if len(verify_data['accounts']) == len(data['accounts']):
                        logger.info("Data verification successful")
                    else:
                        logger.error("Data verification failed - account count mismatch")
                        
                logger.info(f"Account {account_id} saved to local storage")
                print(f"✅ Account saved successfully")
                
                return {
                    "status": "success",
                    "raw_response": api_result or account,
                    "formatted_response": self._format_account_response(account),
                    "account_id": account_id
                }
                
            except Exception as e:
                logger.error(f"Error saving account locally: {str(e)}")
                return {
                    "status": "error",
                    "code": "STORAGE_ERROR",
                    "message": "Failed to save account information."
                }
                
        except Exception as e:
            logger.error(f"Unhandled error in create_account: {str(e)}")
            logger.debug(traceback.format_exc())
            return {
                "status": "error",
                "code": "UNHANDLED_ERROR",
                "message": "An unexpected error occurred while creating the account."
            }
            
    def list_accounts(self) -> List[Dict[str, Any]]:
        """List all accounts in the system."""
        try:
            if not self.accounts_file.exists():
                return []
                
            with open(self.accounts_file) as f:
                data = json.load(f)
                return data.get("accounts", [])
        except Exception as e:
            logger.error(f"Error listing accounts: {str(e)}")
            return []