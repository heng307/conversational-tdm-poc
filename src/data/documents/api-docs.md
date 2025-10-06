# Account Creation API Guide

## Overview
The Create Account API enables programmatic creation of banking products including credit cards and checking accounts.

## Authentication
- Requires API key in Authorization header
- Use test key for sandbox environment
- Production keys require additional verification

## Endpoints

### Create Account
`POST /v1/accounts/create`

#### Required Parameters
```json
{
  "product_type": "venture_x | 360_checking",
  "applicant": {
    "first_name": "string",
    "last_name": "string",
    "email": "string",
    "phone": "string",
    "ssn_last4": "string",
    "date_of_birth": "YYYY-MM-DD",
    "address": {
      "street": "string",
      "city": "string",
      "state": "string",
      "zip": "string"
    }
  },
  "preferences": {
    "paperless": boolean,
    "marketing_opt_in": boolean
  }
}
```

#### Response Format
```json
{
  "status": "success | pending | denied",
  "account_id": "string",
  "product": "venture_x | 360_checking",
  "next_steps": ["string"],
  "digital_access": {
    "online_banking": boolean,
    "mobile_app": boolean
  }
}
```

## Error Handling
- 400: Invalid request (missing/invalid fields)
- 401: Authentication failed
- 403: Insufficient permissions
- 429: Rate limit exceeded
- 500: Internal server error

## Best Practices
1. Always validate input before submitting
2. Handle rate limits with exponential backoff
3. Store account_id securely
4. Check status endpoint for final result
5. Implement proper error handling