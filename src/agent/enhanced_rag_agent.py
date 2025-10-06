"""Enhanced RAG agent that uses vector retrieval and Ollama for LLM interactions."""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from pathlib import Path
from datetime import date, datetime
from src.models.ollama_client import OllamaClient
from src.retrieval.vector_store import VectorStore
from src.utils.config_loader import load_config
from src.agent.query_understanding import classify_intent, QueryContext
from src.integrations.account_tools import AccountTools
from src.integrations.transaction_tools import TransactionTools

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class QueryResult:
    """Data class to hold query processing results."""
    intent: str
    products: list[str]
    entities: Dict[str, Any]
    
    def get_context(self, key: str, default: Any = None) -> Any:
        """Get a value from the query context."""
        if key == 'products':
            return self.products
        elif key == 'intent':
            return self.intent
        else:
            return None
            
    def get_entities(self) -> Dict[str, Any]:
        """Get all entities from the query."""
        return self.entities

# Response templates for different intents
RESPONSE_TEMPLATES = {
    "create_account": """Based on the available information:

💳 To create a {product} account:

{key_steps}

📋 Required Information:
{requirements}

⏱️ Process:
{process}

Need anything else? Just ask!""",

    "product_info": """Let me tell you about the {product}:

✨ Key Benefits:
{benefits}

💡 Important Details:
{details}

Want to learn more about any specific feature?""",

    "requirements": """Here are the requirements for {product}:

✅ Eligibility:
{eligibility}

📝 Required Documents:
{documents}

💭 Additional Considerations:
{considerations}""",

    "process": """Here's how the {product} process works:

🔄 Step-by-Step:
{steps}

⏱️ Timeline:
{timeline}

Need clarification on any step?""",

    "api": """Technical Integration Information:

🔌 API Details:
{api_details}

📝 Required Parameters:
{parameters}

🛠️ Integration Steps:
{steps}"""
}

class EnhancedRagAgent:
    """RAG agent with enhanced knowledge retrieval and formatted responses."""
    
    def __init__(self, config=None, vector_store=None):
        """Initialize the RAG agent with config and vector store."""
        self.config = config or load_config()
        self.llm = OllamaClient(
            base_url=self.config.get("base_url", "http://localhost:11434"),
            model_name=self.config.get("llama_model", "llama3")
        )
        self.vector_store = vector_store
        self.retrieval_tool = None
        
        # Initialize API tools
        # Initialize API tools
        base_url = self.config.get("api_base_url", "http://localhost:8000")
        self.account_tools = AccountTools(base_url=base_url)
        self.transaction_tools = TransactionTools(base_url=base_url)
        
        # Initialize conversation context
        self.query_context = QueryContext()
    
    def rebuild_vector_store(self):
        """Rebuild vector store with all current documents."""
        print("🔄 Initializing vector store...")
        
        # Remove existing vector store
        vector_store_path = Path(self.config.get("vector_store_path", "src/data/vector_store"))
        if vector_store_path.exists():
            print(f"Removing existing vector store: {vector_store_path}")
            import shutil
            shutil.rmtree(vector_store_path)
            
        # Load all documents
        print("📚 Loading all documents...")
        doc_dir = Path(self.config.get("document_directory", "src/data/documents"))
        documents = self._load_documents(doc_dir)
        print(f"✨ Found {len(documents)} documents!")
        
        # Create new vector store
        print("🔨 Creating new vector store...")
        self.vector_store = VectorStore.create_from_documents(
            documents,
            model_name=self.config["llama_model"],
            persist_directory=str(vector_store_path)
        )
        print("✅ Vector store rebuilt successfully!")
        
        # Initialize retrieval tool
        self.retrieval_tool = self.vector_store

    def format_account_params(self, product: str, entities: Dict[str, Any]) -> Dict[str, Any]:
        """Format collected entities into account creation parameters."""
        # Basic required parameters
        params = {
            "product_type": product,
            "name": entities.get("name", ""),  # Must be "name" to match CreateAccountParams
            "email": entities.get("email", ""),
            "account_type": entities.get("account_type", "Personal")
        }
        
        # Optional parameters
        if "ssn_last4" in entities:
            params["ssn_last4"] = entities["ssn_last4"]
        if "dob" in entities:
            params["dob"] = str(entities["dob"]) if isinstance(entities["dob"], date) else entities["dob"]
        if "address" in entities:
            params["address"] = entities["address"]
            
        return params

    def handle_transaction(self, entities: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle transaction posting requests.
        
        Required entities:
        - amount: float
        - merchant: str
        - timestamp: datetime (default: current time)
        """
        # Validate required entities
        required_fields = []
        if not entities.get('amount'):
            required_fields.append('amount')
        if not entities.get('merchant'):
            required_fields.append('merchant name')
            
        if required_fields:
            # Missing required information
            response = f"""To post this transaction, I'll need:

{'✗ Transaction amount' if 'amount' in required_fields else '✓ Amount: $' + str(entities['amount'])}
{'✗ Merchant name' if 'merchant name' in required_fields else '✓ Merchant: ' + entities['merchant']}

Optional details:
{'✓' if entities.get('timestamp') else '○'} Time of transaction

Example: "I spent $50 at Trader Joe's"
"""
            return {
                "type": "need_more_info",
                "message": response,
                "missing_fields": required_fields,
                "collected_entities": entities,
                "response": response
            }
            
        # First get user's accounts
        try:
            accounts_response = self.account_tools.list_accounts()
            logger.info(f"Got accounts response: {accounts_response}")
            
            user_accounts = accounts_response if isinstance(accounts_response, list) else []
            logger.info(f"Processing {len(user_accounts)} accounts")
            
            if not user_accounts:
                return {
                    "type": "error",
                    "message": "No accounts found. Please create an account first.",
                    "response": "I couldn't find any accounts to post the transaction to. Would you like to create an account first?"
                }
            
            # Helper function to get account ID
            def get_account_id(acc):
                """Get account ID from account object, handling different field names."""
                if isinstance(acc, str):
                    return acc
                return acc.get('id') or acc.get('account_id')
            
            # Helper function to get account display info
            def get_account_info(acc):
                """Get formatted account info for display."""
                if isinstance(acc, str):
                    return f"• Account ending in {acc[-4:]}"
                acc_id = get_account_id(acc)
                if not acc_id:
                    return None
                acc_type = acc.get('account_type') or acc.get('type', 'Account')
                return f"• {acc_type} ending in {acc_id[-4:]}"
            
            # Filter out accounts with invalid IDs
            valid_accounts = [acc for acc in user_accounts if get_account_id(acc)]
            logger.info(f"Found {len(valid_accounts)} valid accounts")
            
            if not valid_accounts:
                return {
                    "type": "error",
                    "message": "No valid accounts found",
                    "response": "I couldn't find any valid accounts to post the transaction to. Would you like to create an account first?"
                }
            
            # If user provided last 4 digits, lookup full account ID first
            if entities.get('account_last4'):
                last4 = entities['account_last4'].upper()
                logger.info(f"Looking for account ending in {last4}")
                
                matching_accounts = [acc for acc in valid_accounts 
                                  if get_account_id(acc).upper().endswith(last4)]
                logger.info(f"Found {len(matching_accounts)} matching accounts")
                
                if len(matching_accounts) == 1:
                    # We found a unique match, use it directly
                    account_id = get_account_id(matching_accounts[0])
                    logger.info(f"Selected account with ID: {account_id}")
                    
                    # Post the transaction immediately
                    transaction_params = {
                        "account_id": account_id,
                        "amount": entities['amount'],
                        "merchant": entities['merchant'],
                        "timestamp": entities.get('timestamp', datetime.now())
                    }
                    
                    logger.info(f"Posting transaction with params: {transaction_params}")
                    result = self.transaction_tools.post_transaction(transaction_params)
                    logger.info(f"Got transaction result: {result}")
                    
                    # Clear ongoing transaction
                    if hasattr(self, '_ongoing_transaction'):
                        delattr(self, '_ongoing_transaction')
                        
                    return {
                        "type": "success",
                        "message": "Transaction posted successfully",
                        "transaction": result,
                        "response": f"""✅ Transaction posted successfully:

💰 Amount: ${entities['amount']:.2f}
🏪 Merchant: {entities['merchant']}
⌚ Time: {entities['timestamp'].strftime('%B %d, %Y at %I:%M %p')}
🏦 Account: ending in {account_id[-4:]}

Need anything else?"""
                    }
                elif len(matching_accounts) > 1:
                    logger.info("Multiple matching accounts found")
                    # Multiple accounts with same last 4 (rare but possible)
                    account_list = "\n".join(filter(None, [get_account_info(acc) for acc in matching_accounts]))
                    return {
                        "type": "need_more_info",
                        "message": "Multiple accounts found with those digits",
                        "missing_fields": ["account_id"],
                        "collected_entities": entities,
                        "response": f"I found multiple accounts ending in {last4}:\n\n{account_list}\n\nPlease specify which account type to use."
                    }
            
            # If we get here, show account selection prompt
            logger.info("Showing account selection prompt")
            account_list = "\n".join(filter(None, [get_account_info(acc) for acc in valid_accounts]))
            return {
                "type": "need_more_info",
                "message": "Please specify which account to use",
                "missing_fields": ["account_id"],
                "collected_entities": entities,
                "response": f"Which account would you like to post this transaction to?\n\n{account_list}\n\nPlease specify the last 4 digits of the account."
            }
            
        except Exception as e:
            logger.error(f"Error getting accounts: {str(e)}")
            return {
                "type": "error",
                "message": str(e),
                "response": "Sorry, I'm having trouble accessing your accounts right now. Please try again in a few minutes."
            }

    def _create_account(self, product: str, entities: Dict[str, Any]) -> Dict[str, Any]:
        """
        Helper function to create a single account.
        """
        # Format account parameters for this product
        account_params = self.format_account_params(product, entities)
        
        # Call the account creation API
        try:
            result = self.account_tools.create_account(account_params)
            return result
        except Exception as e:
            logger.error(f"Error creating account: {str(e)}")
            return {
                "status": "error",
                "code": "INTERNAL_ERROR",
                "message": str(e)
            }

    def handle_account_creation(self, query_result: QueryResult) -> Dict[str, Any]:
        """
        Handle account creation requests, supporting multiple products.
        """
        logger.info("Handling account creation for products: %s", query_result.products)
        entities = query_result.get_entities()

        # Check if we have all required information
        if not self.query_context.has_required_info():
            missing_fields = []
            if not self.query_context.collected_entities.get("name"):
                missing_fields.append("name")
            if not self.query_context.collected_entities.get("email"):
                missing_fields.append("email")
            
            logger.info("Missing required fields: %s", missing_fields)
            
            # Generate a helpful response with template
            product_names = []
            for prod in query_result.products:
                if prod == "360_checking":
                    product_names.append("360 Checking Account")
                elif prod == "venture_x":
                    product_names.append("Venture X Credit Card")
            
            products_text = " and ".join(product_names)
            response = f"""To create your {products_text}, I'll need a few details:

{' and '.join(missing_fields).title()} required.

Please provide:
{'✗ Name' if 'name' in missing_fields else '✓ Name: ' + self.query_context.collected_entities['name']}
{'✗ Email' if 'email' in missing_fields else '✓ Email: ' + self.query_context.collected_entities['email']}

Optional information:
{'✓' if self.query_context.collected_entities.get('ssn_last4') else '○'} Last 4 digits of SSN
{'✓' if self.query_context.collected_entities.get('dob') else '○'} Date of Birth
{'✓' if self.query_context.collected_entities.get('address') else '○'} Address

Example: "My name is John Doe and my email is john@example.com"
"""
            
            return {
                "type": "need_more_info",
                "message": response,
                "missing_fields": missing_fields,
                "collected_entities": dict(self.query_context.collected_entities),
                "products": query_result.products,
                "response": response
            }

        # Create accounts
        try:
            # Try to create all accounts
            created_accounts = []
            for prod in query_result.products:
                result = self._create_account(prod, entities)
                if result["status"] == "success":
                    created_accounts.append(result)
                else:
                    # If any account creation fails, report the error
                    if result.get("code") == "VALIDATION_ERROR":
                        response = "Sorry, there seems to be an issue with some of your information:\n"
                        for error in result.get("details", []):
                            response += f"• {error.get('msg', 'Unknown error')}\n"
                    elif result.get("code") == "CONNECTION_ERROR":
                        response = "Sorry, I'm having trouble connecting to our account service right now. Please try again in a few minutes."
                    elif result.get("code") == "TIMEOUT":
                        response = "Sorry, the request is taking longer than expected. Please try again."
                    else:
                        response = f"Sorry, there was an error creating your accounts: {result.get('message', 'Unknown error')}"
                    return {
                        "type": "error",
                        "message": response,
                        "error": result.get("message", "Unknown error"),
                        "created_accounts": created_accounts,
                        "response": response
                    }
            
            # All accounts created successfully
            if len(created_accounts) > 0:
                # Reset conversation context after successful creation
                self.query_context = QueryContext()
                
                # Format multi-account response
                response = "🎉 Great news! Here are your new accounts:\n\n"
                for result in created_accounts:
                    response += f"{result['formatted_response']}\n\n"
                response += "Need help with anything else?"
                
                return {
                    "type": "success",
                    "message": "Accounts created successfully",
                    "created_accounts": created_accounts,
                    "response": response
                }
                
        except Exception as e:
            logger.error(f"Error creating accounts: {str(e)}")
            response = "Sorry, something went wrong while creating your accounts. Please try again in a few minutes."
            return {
                "type": "error",
                "message": str(e),
                "response": response
            }
    
    def query(self, question: str) -> Dict[str, Any]:
        """
        Process a user query through the RAG pipeline with Ollama LLM.
        
        Uses intent classification and structured responses:
        1. Classifies intent and extracts entities
        2. Retrieves relevant context based on intent/entities
        3. Generates formatted response using templates
        """
        try:
            if not self.retrieval_tool:
                self.rebuild_vector_store()
                
            # Keep track of ongoing transaction
            ongoing_transaction = getattr(self, '_ongoing_transaction', None)
                
            # Classify intent and extract entities using conversation context
            logger.info(f"Processing query: {question}")
            intent, product, new_entities = classify_intent(question, self.query_context)
            
            # If we have an ongoing transaction and this looks like an account selection
            if ongoing_transaction and not new_entities.get('amount') and not new_entities.get('merchant'):
                # Preserve transaction details but update with any new entities
                entities = {**ongoing_transaction, **new_entities}
            else:
                entities = new_entities
                if intent == 'post_transaction':
                    # Store transaction details for follow-up questions
                    self._ongoing_transaction = entities
                    
            logger.info(f"Classified intent: {intent}, product: {product}, entities: {entities}")
        except Exception as e:
            logger.error(f"Error processing query: {str(e)}")
            return {
                "type": "error",
                "question": question,
                "error": str(e),
                "response": "I'm sorry, I'm having trouble understanding your request. Could you please rephrase it?"
            }
        
        # Get relevant context from vector store
        results = []
        try:
            results = self.retrieval_tool.get_relevant_documents(question)
        except Exception as e:
            print(f"Warning: Error getting relevant documents: {str(e)}")
        
        # Handle case when no relevant context is found
        if not results:
            # For account creation, we can proceed without context
            if intent == "create_account":
                context = ""
            else:
                # For other intents, use fallback response
                response = self._handle_unknown_query(question, intent, product)
                return {
                    "type": "general_response",
                    "question": question,
                    "intent": intent,
                    "product": product,
                    "entities": entities,
                    "response": response,
                    "needs_more_info": not self.query_context.has_required_info()
                }
        
        # Build context and prompt based on intent
        try:
            context = "\n\n".join(doc.page_content for doc in results[:2]) if results else ""
            logger.info("Building prompt with context length: %d", len(context))
        except Exception as e:
            logger.error(f"Error building context: {str(e)}")
            context = ""
        
        # For account creation or transaction posting, skip RAG and go straight to handling
        if intent == "create_account":
            logger.info("Handling account creation request directly")
            return self.handle_account_creation(query_result=QueryResult(
                intent=intent,
                products=[product] + entities.get("additional_products", []),
                entities=entities
            ))
        elif intent == "post_transaction":
            logger.info("Handling transaction request")
            return self.handle_transaction(entities)

        # For other intents, continue with RAG process
        try:
            prompt = self._build_intent_prompt(
                question, intent, product, entities, context
            )
            logger.info("Built prompt successfully")
        except Exception as e:
            logger.error(f"Error building prompt: {str(e)}")
            prompt = f"You are a helpful banking assistant. Answer this question: {question}"
            
            # Handle account creation specially
            if intent == "create_account":
                logger.info("Handling account creation request")
                return self.handle_account_creation(query_result=QueryResult(
                    intent=intent,
                    products=[product] + entities.get("additional_products", []),
                    entities=entities
                ))
        else:
            try:
                # Generate informational response
                raw_response = self.llm.generate(prompt)
                response = self._format_response(
                    raw_response, intent, product, entities
                )
            except Exception as e:
                logger.error(f"Error generating response: {str(e)}")
                # Fallback to template response on error
                sections = {
                    "benefits": "• Feature information temporarily unavailable",
                    "details": "• Please try again later",
                }
                try:
                    response = RESPONSE_TEMPLATES.get(
                        intent, 
                        "Sorry, I'm having trouble generating a response right now. Please try again."
                    ).format(
                        product=product.replace("_", " ").title() if product else "account",
                        **self._get_default_sections()
                    )
                except Exception as format_error:
                    logger.error(f"Error formatting template response: {str(format_error)}")
                    response = "I apologize, but I'm having trouble processing your request. Please try again."
        
        # Return final response with all relevant information
        return {
            "type": "rag_response" if results else "general_response",
            "question": question,
            "intent": intent,
            "product": product,
            "entities": entities,
            "response": response,
            "needs_more_info": not self.query_context.has_required_info(),
            "collected_entities": dict(self.query_context.collected_entities),
            "retrieved_docs": [doc.page_content for doc in results] if results else []
        }
        
    def _handle_unknown_query(
        self, question: str, intent: str, product: Optional[str]
    ) -> str:
        """Handle queries with no relevant context."""
        prompt = f"""You are a helpful banking assistant. The user asks: "{question}"
        
        Their intent seems to be: {intent}
        Product mentioned: {product or "None"}
        
        Since I don't have specific information about this in my knowledge base,
        please provide a polite response explaining that you can help with:
        - Information about Venture X credit cards
        - Information about 360 checking accounts
        - Account creation process and requirements
        - API integration details
        
        Response:"""
        return self.llm.generate(prompt)
        
    def _build_intent_prompt(
        self, question: str, intent: str, product: Optional[str],
        entities: Dict[str, Any], context: str
    ) -> str:
        """Build prompt based on classified intent."""
        if intent == "create_account":
            return f"""You are a helpful banking assistant. The user wants to create a {product or 'bank'} account.

Context about our account creation process:
{context}

Question: {question}

Please provide a step-by-step guide including:
1. Requirements and eligibility
2. Application process steps
3. Timeline and what to expect
4. Any important considerations

Format with clear sections and bullet points."""

        elif intent == "product_info":
            return f"""You are a helpful banking assistant. The user wants to learn about {product or 'our products'}.

Context about the product:
{context}

Question: {question}

Please structure your response with:
1. Key Benefits (3-4 most important ones)
2. Important Details (fees, requirements, etc.)
3. Unique Features
4. A brief note about how to apply

Use bullet points for clarity."""

        elif intent == "api":
            return f"""You are a technical banking assistant. The user has a question about our API integration.

API Documentation:
{context}

Question: {question}

Please provide:
1. Relevant endpoint details
2. Required parameters
3. Example usage or steps
4. Any important considerations

Use code blocks for examples and clear sections."""

        # Default analysis prompt
        return f"""You are a helpful banking assistant. Analyze this information and answer the user's question.

Context:
{context}

Question: {question}
Intent detected: {intent}
Product mentioned: {product or 'None'}
Additional entities: {entities}

Please provide a clear, structured response with:
1. Direct answer to the question
2. Relevant details and benefits
3. Next steps or recommendations

Use bullet points and clear sections."""
        
    def _format_response(
        self, raw_response: str, intent: str, product: Optional[str],
        entities: Dict[str, Any]
    ) -> str:
        """Format the raw LLM response using templates if available."""
        if intent in RESPONSE_TEMPLATES and product:
            try:
                # Extract sections from raw response using simple heuristics
                sections = self._extract_sections(raw_response)
                
                # Try to fill template
                return RESPONSE_TEMPLATES[intent].format(
                    product=product.replace("_", " ").title(),
                    **sections
                )
            except Exception:
                # Fallback to raw response if template filling fails
                pass
                
        return raw_response
        
    def _extract_sections(self, text: str) -> Dict[str, str]:
        """Extract sections from raw response for template filling."""
        sections = {}
        
        # Simple section extraction based on common patterns
        if "requirements:" in text.lower():
            sections["requirements"] = self._extract_between(
                text.lower(), "requirements:", "\n\n"
            )
            
        if "benefits:" in text.lower():
            sections["benefits"] = self._extract_between(
                text.lower(), "benefits:", "\n\n"
            )
            
        if "steps:" in text.lower():
            sections["steps"] = self._extract_between(
                text.lower(), "steps:", "\n\n"
            )
            
        # Add default values for all template fields
        sections.setdefault("key_steps", "• Fill out the online application\n• Provide required documentation\n• Submit for review")
        sections.setdefault("requirements", "• Valid government-issued ID\n• Email address\n• Social Security Number")
        sections.setdefault("process", "• Application review: 1-2 business days\n• Account setup: Same day if approved\n• Card delivery: 5-7 business days")
        sections.setdefault("benefits", "• No monthly fees\n• High-yield interest\n• Free online banking")
        sections.setdefault("details", "• FDIC insured\n• Mobile app access\n• 24/7 customer support")
        sections.setdefault("timeline", "• Application: 5-10 minutes\n• Decision: Usually instant\n• Setup: Same day")
        sections.setdefault("api_details", "• RESTful API\n• JSON format\n• HTTPS endpoints")
        sections.setdefault("parameters", "• API key required\n• JSON payload\n• Standard HTTP methods")
        sections.setdefault("steps", "1. Submit application\n2. Verify identity\n3. Fund account")
        sections.setdefault("eligibility", "• Must be 18 or older\n• Valid US address\n• Social Security Number")
        sections.setdefault("documents", "• Government ID\n• Proof of address\n• Social Security card")
        sections.setdefault("considerations", "• Minimum opening deposit may apply\n• Mobile app required for some features")
        
        return sections
        
    def _extract_between(self, text: str, start: str, end: str) -> str:
        """Extract text between two markers."""
        try:
            after_start = text.split(start)[1]
            before_end = after_start.split(end)[0]
            return before_end.strip()
        except IndexError:
            return ""
            
    def _get_default_sections(self) -> Dict[str, str]:
        """Get default sections for response templates."""
        return {
            "key_steps": "• Fill out the online application\n• Provide required documentation\n• Submit for review",
            "requirements": "• Valid government-issued ID\n• Email address\n• Social Security Number",
            "process": "• Application review: 1-2 business days\n• Account setup: Same day if approved\n• Card delivery: 5-7 business days",
            "benefits": "• No monthly fees\n• High-yield interest\n• Free online banking",
            "details": "• FDIC insured\n• Mobile app access\n• 24/7 customer support",
            "timeline": "• Application: 5-10 minutes\n• Decision: Usually instant\n• Setup: Same day",
            "api_details": "• RESTful API\n• JSON format\n• HTTPS endpoints",
            "parameters": "• API key required\n• JSON payload\n• Standard HTTP methods",
            "steps": "1. Submit application\n2. Verify identity\n3. Fund account",
            "eligibility": "• Must be 18 or older\n• Valid US address\n• Social Security Number",
            "documents": "• Government ID\n• Proof of address\n• Social Security card",
            "considerations": "• Minimum opening deposit may apply\n• Mobile app required for some features"
        }
    
    def _load_documents(self, directory: Path) -> List[Any]:
        """Load all documents from the specified directory."""
        if not directory.exists():
            directory.mkdir(parents=True)
            # Create sample docs for testing
            (directory / "sample.md").write_text(
                "# Sample Knowledge\nThis is a test document."
            )
        
        # TODO: Implement proper document loading with source tracking
        from langchain_community.document_loaders import DirectoryLoader
        loader = DirectoryLoader(str(directory))
        return loader.load()