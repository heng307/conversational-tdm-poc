"""Enhanced query understanding with context tracking."""

import re
import logging
from typing import Dict, Any, Tuple, Optional
from datetime import datetime, timedelta

class QueryContext:
    """Track conversation context and accumulate entity information."""
    
    def __init__(self):
        self.current_intent = None
        self.current_product = None
        self.collected_entities = {}
        self.conversation_state = "initial"  # initial, collecting_info, confirming
    
    def update(self, intent: str, product: str, entities: Dict[str, Any]):
        """Update context with new information."""
        if intent:
            self.current_intent = intent
        if product:
            self.current_product = product
        if entities:
            # Only update if new values are not empty and not already set
            for key, value in entities.items():
                if value and key not in self.collected_entities:
                    self.collected_entities[key] = value
    
    def has_required_info(self) -> bool:
        """Check if we have all required information."""
        required = {'name', 'email'}
        return all(key in self.collected_entities for key in required)

def extract_entities(text: str) -> Dict[str, Any]:
    """Extract entities from text using regex patterns."""
    entities = {}
    
    # Extract transaction amount
    amount_patterns = [
        r'\$(\d+(?:\.\d{2})?)',  # $12.34
        r'(\d+(?:\.\d{2})?)\s*dollars?',  # 12.34 dollars
    ]
    for pattern in amount_patterns:
        amount_match = re.search(pattern, text, re.IGNORECASE)
        if amount_match:
            entities['amount'] = float(amount_match.group(1))
            break
            
    # Extract merchant name
    merchant_patterns = [
        r'(?:at|in|from)\s+((?:[A-Za-z][A-Za-z\'\s&\-.]*[A-Za-z]+))(?:\s+using|\s+with|\s+via|\s+card|\s*$)',  # Common prepositions
        r'(?:spent|paid|bought|purchased)\s+(?:at|in|from)\s+((?:[A-Za-z][A-Za-z\'\s&\-.]*[A-Za-z]+))',  # Action verbs
    ]
    
    # Add debug logging
    logger = logging.getLogger(__name__)
    logger.info(f"Trying to extract merchant from text: {text}")
    
    # Words that should not be considered merchant names
    invalid_merchants = {'card', 'account', 'checking', 'credit', 'venture', 'application', 
                        'name', 'email', 'bank', 'branch', 'service', 'support', 'help'}
    
    # Try each pattern
    for pattern in merchant_patterns:
        merchant_match = re.search(pattern, text, re.IGNORECASE)  # Make case-insensitive
        if merchant_match:
            merchant_name = merchant_match.group(1).strip()
            logger.info(f"Found merchant match: {merchant_name}")
            
            # Filter out obviously invalid matches
            first_word = merchant_name.split()[0].lower()
            
            if first_word not in invalid_merchants and len(merchant_name) >= 2:
                entities['merchant'] = merchant_name
                logger.info(f"Accepted merchant name: {merchant_name}")
                break
            else:
                logger.info(f"Rejected merchant name: {merchant_name}")
    
    if 'merchant' not in entities:
        logger.info("No valid merchant name found")
            
    # Extract transaction time
    now = datetime.now()
    time_entities = {}
    
    # Extract time of day
    time_patterns = [
        (r'(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)', 
         lambda m: now.replace(
             hour=int(m.group(1)) + (12 if m.group(3).lower() == 'pm' and int(m.group(1)) != 12 else 0),
             minute=int(m.group(2)) if m.group(2) else 0,
             second=0, microsecond=0)),
        (r'(\d{1,2})(?::(\d{2}))?\s*(?:in the\s+)?(morning|afternoon|evening)', 
         lambda m: now.replace(
             hour=int(m.group(1)) + (12 if m.group(3) in ['afternoon', 'evening'] and int(m.group(1)) != 12 else 0),
             minute=int(m.group(2)) if m.group(2) else 0,
             second=0, microsecond=0))
    ]
    
    # Extract date
    date_patterns = [
        (r'today', lambda m: now),
        (r'yesterday', lambda m: now - timedelta(days=1)),
        (r'tomorrow', lambda m: now + timedelta(days=1)),
        (r'last\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)', 
         lambda m: now - timedelta(days=(now.weekday() - {'monday':0, 'tuesday':1, 'wednesday':2, 'thursday':3, 
                                                         'friday':4, 'saturday':5, 'sunday':6}[m.group(1).lower()] + 7) % 7)),
        (r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2})(?:st|nd|rd|th)?(?:\s*,?\s*(\d{4}))?',
         lambda m: datetime.strptime(
             f"{m.group(1)} {m.group(2)} {m.group(3) or now.year}", 
             "%B %d %Y"))
    ]
    
    # Try to extract time first
    for pattern, parser in time_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                time_entities['time'] = parser(match)
                break
            except (ValueError, TypeError):
                continue
    
    # Then try to extract date
    for pattern, parser in date_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                time_entities['date'] = parser(match)
                break
            except (ValueError, TypeError):
                continue
    
    # Combine date and time if we have both
    if 'date' in time_entities and 'time' in time_entities:
        entities['timestamp'] = time_entities['date'].replace(
            hour=time_entities['time'].hour,
            minute=time_entities['time'].minute
        )
    # If we only have time, use today's date
    elif 'time' in time_entities:
        entities['timestamp'] = time_entities['time']
    # If we only have date, use current time
    elif 'date' in time_entities:
        entities['timestamp'] = time_entities['date']
    # Default to current time if no time specified
    else:
        entities['timestamp'] = now
    
    # Extract email
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    email_matches = list(re.finditer(email_pattern, text))
    if email_matches:
        # Take the last match if multiple found (usually the most complete one)
        entities['email'] = email_matches[-1].group()
    
    # Only try to extract name if we see a clear name indicator
    name_indicators = {
        'with name', 'name is', 'my name is', 'i am', "i'm", 'this is',
        'for', 'named', 'call me', 'name:', 'customer:', 'client:'
    }
    
    has_name_indicator = any(indicator in text.lower() for indicator in name_indicators)
    if has_name_indicator:
        name_patterns = [
            # After explicit name indicators
            r'(?:with\s+name|name\s+is|name:|called)\s+([A-Z][A-Za-z]+\s+[A-Z][A-Za-z]+)(?:\s+and|\s+\(|\s+with|\s+ssn|\s+email|$)',
            # After personal pronouns
            r'(?:my\s+name\s+is|i\s+am|i\'m|this\s+is)\s+([A-Z][A-Za-z]+\s+[A-Z][A-Z][A-Za-z]+)(?:\s+and|\s+\(|\s+with|\s+ssn|\s+email|$)',
            # After prepositions
            r'(?:for|named)\s+([A-Z][A-Za-z]+\s+[A-Z][A-Za-z]+)(?:\s+\(|\s+ssn|\s+email|$)',
            # Asian name format with name indicator
            r'(?:name\s+is|called)\s+([A-Z][A-Za-z]+\s+[A-Z][A-Za-z]+)(?:\s+and|\s+\(|\s+with|\s+ssn|\s+email|$)'
        ]
        
        # Words that should not be considered names
        invalid_names = {'card', 'account', 'checking', 'credit', 'venture', 'application', 'name', 'email',
                        'bank', 'branch', 'service', 'support', 'help', 'create', 'open', 'make', 'post', 'send'}
        
        for pattern in name_patterns:
            name_match = re.search(pattern, text, re.IGNORECASE)
            if name_match:
                name = name_match.group(1).strip().title()  # Title case for consistency
                parts = name.split()
                
                # Accept any two-word or three-word combination where:
                # 1. Each word is at least 2 characters
                # 2. No word is in the invalid list
                # 3. Each word starts with a letter
                if (len(parts) in [2, 3] and
                    not any(part.lower() in invalid_names for part in parts) and
                    all(len(part) >= 2 and part[0].isalpha() for part in parts)):
                    
                    entities['name'] = name
                    print(f"\n👤 Found name: {name}")  # Add debug output
                    break
                else:
                    print(f"\n⚠️ Rejected name '{name}' - invalid format or contains invalid words")
    
    # Extract account ID or last 4 digits
    account_patterns = [
        # Full account ID patterns
        r'account\s+id:?\s*([A-Z0-9]+)',  # Account ID: ACC000123
        r'account\s+number:?\s*([A-Z0-9]+)',  # Account number: ACC000123
        r'\b(ACC[0-9]{6})\b',  # Raw ACC000123 format
        
        # Last 4 patterns
        r'account\s+(?:ending\s+in\s+|number\s+)?(?:x+|[*]+)?([A-Za-z0-9]{4})',  # account ending in E857 or account ****E857
        r'ending\s+in\s+([A-Za-z0-9]{4})',  # ending in E857
        r'account\s+(?:number\s+)?([A-Za-z0-9]{4})',  # account E857
        r'\b([A-Z0-9]{4})\b(?=\s*$)',  # E857 at the end of text
    ]
    
    for pattern in account_patterns:
        account_match = re.search(pattern, text, re.IGNORECASE)
        if account_match:
            account_id = account_match.group(1)
            if account_id.startswith('ACC'):
                entities['account_id'] = account_id  # Store full ID
            else:
                entities['account_last4'] = account_id  # Store last 4 only
            break
    
    # Extract SSN (last 4 or full)
    ssn_pattern = r'(?:ssn|social)\s*:?\s*(\d{3,4})'
    ssn_match = re.search(ssn_pattern, text, re.IGNORECASE)
    if ssn_match:
        entities['ssn_last4'] = ssn_match.group(1)[-4:]  # Only keep last 4 digits
    
    # Extract date of birth
    dob_patterns = [
        r'(?:dob|birth|born)\s*:?\s*(\d{4}-\d{2}-\d{2})',
        r'(?:dob|birth|born)\s*:?\s*(\d{2}/\d{2}/\d{4})',
        r'(?:dob|birth|born)\s*:?\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})'
    ]
    
    for pattern in dob_patterns:
        dob_match = re.search(pattern, text, re.IGNORECASE)
        if dob_match:
            try:
                dob_str = dob_match.group(1)
                # Convert to standard format
                if '/' in dob_str:
                    dob = datetime.strptime(dob_str, '%m/%d/%Y').date()
                elif '-' in dob_str:
                    dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
                else:
                    dob = datetime.strptime(dob_str, '%B %d, %Y').date()
                entities['dob'] = dob
                break
            except ValueError:
                continue
    
    # Extract account type
    type_pattern = r'type\s*:?\s*(Personal|Business)'
    type_match = re.search(type_pattern, text, re.IGNORECASE)
    if type_match:
        entities['account_type'] = type_match.group(1).title()
    
    # Extract address
    address_pattern = r'address\s*:?\s*([^,]+(?:,\s*[^,]+)*)'
    address_match = re.search(address_pattern, text, re.IGNORECASE)
    if address_match:
        entities['address'] = address_match.group(1).strip()
    
    # Extract ID
    id_pattern = r'(?:id|identification)\s*:?\s*(\w+)'
    id_match = re.search(id_pattern, text, re.IGNORECASE)
    if id_match:
        entities['government_id'] = id_match.group(1)
    
    return entities

def classify_intent(text: str, context: Optional[QueryContext] = None) -> Tuple[str, str, Dict[str, Any]]:
    """
    Classify intent and extract entities from text, using context if available.
    
    Returns:
        Tuple of (intent, product, entities)
    """
    text = text.lower()
    
    # Initialize or use existing context
    if context is None:
        context = QueryContext()
    
    # Extract entities
    new_entities = extract_entities(text)
    
    # Combine with existing entities
    entities = {**context.collected_entities, **new_entities}
    
    # Check for transaction posting first (takes precedence)
    if (any(re.search(pattern, text) for pattern in INTENT_PATTERNS["post_transaction"]) or
        (new_entities.get('amount') and new_entities.get('merchant'))):
        intent = "post_transaction"
        return intent, None, new_entities  # Return immediately for transactions
            
    # For other cases, identify product
    product = None
    for prod_name, patterns in PRODUCT_PATTERNS.items():
        if any(re.search(pattern, text) for pattern in patterns):
            product = prod_name
            break
            
    # If no product found in text but exists in context, use that
    if not product and context.current_product:
        product = context.current_product
    
    # Get intent with confidence score
    intent, confidence = calculate_intent_scores(text, product)
    
    # Special case for account creation
    if any(word in text for word in ['create', 'open', 'new']):
        intent = 'create_account'
        products = []
        if '360' in text or 'checking' in text:
            products.append('360_checking')
        if 'venture' in text or 'card' in text:
            products.append('venture_x')
            
        # If no specific product mentioned but "and" in text, try to infer both
        if 'and' in text and not products:
            if any(word in text for word in ['account', 'banking']):
                products.append('360_checking')
            if any(word in text for word in ['card', 'credit']):
                products.append('venture_x')
                
        # Set product to first found, store others in entities
        if products:
            product = products[0]
            if len(products) > 1:
                entities['additional_products'] = products[1:]
    
    # Use context if no new intent found
    if intent == "unknown" and context.current_intent:
        intent = context.current_intent
    
    # Add feature entities based on intent
    if intent == "product_info":
        features = []
        if "fee" in text or "cost" in text:
            features.append("fees")
        if "benefits" in text or "perks" in text:
            features.append("benefits")
        if features:
            entities["features"] = features
            
    # Update context with new information
    context.update(intent, product, new_entities)
    
    return intent, product, entities

from typing import Dict, Any, Tuple, Optional, List
import re

# Intent patterns with examples for better matching
INTENT_PATTERNS = {
    "post_transaction": [
        r"(?i)(?:post|create|make|add|record)\s+(?:a\s+)?(?:transaction|purchase|payment|charge)",
        r"(?i)(?:spent|charged|paid|bought|purchased)\s+(?:at|from|in|with)",
    ],
    "cost": [
        r"(?i)(?:年费|cost|fee|利率|apr|年利率)",
        r"(?i)how.*much",
        r"(?i)(?:多少钱|价格|收费)",
    ],
    "benefits": [
        r"(?i)(?:福利|benefits|feature|reward|权益)",
        r"(?i)(?:什么|what.*(?:include|offer|come))",
        r"(?i)(?:包含|tell.*about.*feature)",
    ],
    "comparison": [
        r"(?i)(?:compare|比较)",
        r"(?i)(?:better|更好|which)",
        r"(?i)(?:vs|or|versus|还是|哪个)",
    ],
    "eligibility": [
        r"(?i)(?:eligib|requirement|condition|条件)",
        r"(?i)(?:qualify|资格)",
        r"(?i)can.*(?:get|apply|approved)",
        r"(?i)(?:需要|才能申请|申请.*条件)",
    ],
    "apply_steps": [
        r"(?i)(?:how.*apply|申请步骤|怎么.*(?:申请|办理))",
        r"(?i)(?:process|流程|步骤)",
        r"(?i)application.*process",
        r"(?i)(?:申请.*(?:process|流程|步骤))",
    ],
    "product_info": [
        r"(?i)(?:what is|tell.*about|explain|describe)",
        r"(?i)learn more",
    ],
    "api": [
        r"(?i)(?:api|endpoint|integration|sdk)",
        r"(?i)(?:how.*integrate|technical|develop)",
    ],
}

# Product extraction patterns
PRODUCT_PATTERNS = {
    "venture_x": [
        r"(?i)venture[ -]?x",
        r"(?i)venturex",
        r"(?i)\bvx\b",
    ],
    "360_checking": [
        r"(?i)360[ -]?checking",
        r"(?i)checking.?360",
        r"(?i)\b360\b",
    ],
}

def calculate_intent_scores(query: str, product: Optional[str] = None) -> Tuple[str, float]:
    """
    Calculate intent scores for a query.
    
    Args:
        query: The query text
        product: Optional product already identified
        
    Returns:
        Tuple of (intent, confidence_score)
    """
    max_score = 0
    final_intent = "unknown"
    
    # Clean query
    query = query.strip().lower()
    
    # Score intents
    for intent_name, patterns in INTENT_PATTERNS.items():
        score = 0
        for pattern in patterns:
            match = re.search(pattern, query)
            if match:
                # Base match score
                base_score = 1.0
                
                # Check for early match bonus
                if match.start() < len(query) / 3:
                    base_score += 0.5
                    
                # Extra weight for strong signals
                pattern_lower = pattern.lower()
                if intent_name == "cost" and re.search(r"(?:fee|cost|price|charge|年费|价格)", pattern_lower):
                    base_score += 1.0
                elif intent_name == "benefits" and re.search(r"(?:benefits?|reward|feature)", pattern_lower):
                    base_score += 0.75
                elif intent_name == "eligibility" and re.search(r"(?:eligib|requirement|condition)", pattern_lower):
                    base_score += 0.75
                elif intent_name == "apply_steps" and re.search(r"(?:apply|process|steps?)", pattern_lower):
                    base_score += 0.75
                
                # Context bonus
                if intent_name == "cost" and "what" in query and re.search(r"(?:fee|charge|price|cost)", query):
                    base_score += 1.5
                
                # Product context bonus
                if product:
                    if intent_name == "cost" and re.search(f"(?:cost|fee).*{product}", query):
                        base_score += 1.0
                    elif intent_name == "benefits" and re.search(f"(?:benefits?|rewards?).*{product}", query):
                        base_score += 1.0
                
                score += base_score

        if score > max_score:
            max_score = score
            final_intent = intent_name
            
    confidence = max_score / (len(INTENT_PATTERNS[final_intent]) * 1.5) if final_intent in INTENT_PATTERNS else 0
    return final_intent, confidence