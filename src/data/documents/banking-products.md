# Banking Products Knowledge Base

## Venture X Credit Card

Venture X is a premium travel rewards credit card from Capital One.

Key Features:
- International acceptance worldwide
- Airport lounge access through Priority Pass and Capital One Lounges
- Earn 2x miles on all purchases
- Travel and purchase protection benefits
- Metal card design

## 360 Checking Account

Capital One 360 Checking is an online checking account with no monthly fees.

Key Features:
- No minimum balance requirements
- Early direct deposit access (up to 2 days early)
- Zelle integration for peer-to-peer payments
- Mobile check deposit
- Large ATM network access
- No foreign transaction fees

## Account Creation Process

To create new accounts programmatically:

1. Use the Create Account task API
2. Required parameters:
   - Product type (venture_x or 360_checking)
   - Applicant profile with:
     - Name
     - Contact information
     - SSN (last 4 for demo)
3. The task returns:
   - Account ID
   - Product confirmation
   - Status notes