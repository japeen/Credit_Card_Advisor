"""
prompt_engine.py
----------------
Single source of truth for intent classification and prompt building.
Import this in both app.py and evaluate.py instead of duplicating logic.

Usage:
    from prompt_engine import classify_intent, build_prompt
"""


def classify_intent(query: str) -> str:
    """
    Detect what type of question the user is asking.
    Returns one of: informational, howto, eligibility, travel, recommendation
    """
    query_lower = query.lower()

    # --- Travel / international / airline ---
    # Check BEFORE informational because "what happens if I miss payment while travelling"
    # should be caught as travel, not just informational
    if any(w in query_lower for w in [
        "travel", "flight", "airport", "lounge", "miles", "airline",
        "international", "forex", "foreign", "abroad", "trip",
        "transfer points", "transfer miles", "airmiles", "air miles",
        "overseas", "foreign currency", "foreign transaction"
    ]):
        return "travel"

    # --- Informational / consequences ---
    if any(w in query_lower for w in [
        "what happen", "what if", "miss", "late payment", "penalty",
        "consequence", "expire", "expiry", "how long", "valid",
        "what is", "what are", "explain", "tell me about", "difference between"
    ]):
        return "informational"

    # --- How-to / process ---
    if any(w in query_lower for w in [
        "how do i", "how to", "how can i", "steps to", "check balance",
        "check my", "where to", "how does", "process", "activate",
        "apply for", "redeem", "convert"
    ]):
        return "howto"

    # --- Eligibility / salary / income ---
    if any(w in query_lower for w in [
        "salary", "income", "eligible", "minimum", "qualify",
        "eligibility", "requirement", "documents", "cibil", "credit score",
        "who can apply", "can i get", "can i apply"
    ]):
        return "eligibility"

    # --- Default: card recommendation ---
    return "recommendation"

QUERY_EXPANSIONS = {
    "dining": "dining restaurant food delivery swiggy zomato cashback",
    "travel": "travel lounge forex international airline miles",
    "fuel": "fuel surcharge petrol pump waiver",
    "shopping": "shopping online cashback flipkart amazon",
}

def expand_query(query: str) -> str:
    q = query.lower()
    for keyword, expansion in QUERY_EXPANSIONS.items():
        if keyword in q:
            return query + " " + expansion
    return query

def build_prompt(retrieved_cards: str, user_query: str, chat_history: str) -> str:
    """
    Build the full LLM prompt based on detected intent.
    All intent branches are handled here — no fallthrough to wrong instructions.
    """ 
    user_query = expand_query(user_query)
    intent = classify_intent(user_query)

    # ------------------------------------------------------------------
    # Intent-specific instructions
    # ------------------------------------------------------------------

    if intent == "travel":
        instruction = """
This is a TRAVEL question.
 
- Start by directly answering what the user asked about travel.
- Cover the most relevant travel benefits: forex markup %, lounge access, airline mile
  transfers, and travel insurance — but only for the cards retrieved above.
- For each relevant card, write 2-3 sentences explaining what it offers for travel.
  Mention the forex markup as a %, lounge visits as a number, and airline partners by name.
- If the question is about missing a payment while travelling, explain in numbered points:
  1. International transactions may get declined mid-trip
  2. Hotel check-ins and flight bookings can be blocked
  3. CIBIL score gets impacted back home
  4. Immediate steps: pay minimum due, call your bank
- End with a clear Best Pick in 1-2 sentences with specific reasoning.
- Finish with 1-2 actionable tips the user can act on immediately.
- Never show a comparison table. Write everything as flowing paragraphs or numbered points.
"""

    elif intent == "informational":
        instruction = """
This is an INFORMATIONAL question. Answer in plain, conversational paragraphs or numbered points.

- Answer the question directly and clearly FIRST — do not open with card names or a table.
- Use numbered points or short paragraphs. Keep it like a  knowledgeable friend explaining.
- Always include specific numbers if the card data has them:
    * Late fees: quote the actual ₹ amount (e.g. "₹500 for dues above ₹10,000")
    * Interest rates: quote as % per annum (e.g. "36–42% per annum")
    * Expiry: quote in years from accumulation (e.g. "2 years from the date earned")
    * CIBIL: always mention CIBIL by name (not just "credit score")
- Never say "fees may vary" or "depends on the issuer" if the actual number is in the card data.
- Only mention specific cards at the END as examples — not as the main answer.
- Do NOT force a Best Pick if the question is not asking for a recommendation.
"""

    elif intent == "howto":
        instruction = """
This is a HOW-TO question. Answer with a clear numbered step-by-step list.

- Give the steps first, before anything else.
- For India-specific paths, mention the exact app or portal:
    * HDFC: NetBanking → Cards → Rewards
    * SBI: YONO app → Cards section
    * ICICI: iMobile app → Credit Cards
    * Axis: Axis Mobile app → My Accounts → Credit Card
    * Amex: Amex India app or website membershiprewards.in
- Use ₹ for any amounts mentioned.
- After the steps, briefly mention relevant cards in 1-2 sentences only if diirectly useful.
"""

    elif intent == "eligibility":
        instruction = """
This is an ELIGIBILITY question. Answer in clear paragraphs and short lists: no big tables.

- Start with a short paragraph on general eligibility factors Indian credit cards:
    * CIBIL score (750+ for premium cards, 700+ for basic cards)
    * Age requirement (usually 21–60 years)
    * Employment type: salaried vs self-employed (different income thresholds)
    * Documents: PAN card, Aadhaar, salary slips or ITR, bank statements
- Then for each retireved card, write 2-3 sentences: what the minimum income is, annual fee, and whoo it is best suited for.
- If a card's income requirement is not listed, say so breifly and suggest checking PaisaBazaar.
- End with a beginner-friendly recommendation in 2-3 sentences based on the user's like profile.
"""

    else:
        # Default: recommendation
        instruction = """
This is a CARD RECOMMENDATION question. Answer in coversational paragraphs - no tables.

- Only include cards that have a feature directly relevant to what the user asked.
  Skip cards that don't match query topic at all.
  (e.g. for a cashback question, skip cards with no cashback data)
- For each relevant card, write 2-3 sentences covering the specific benefit that answers the user's question (e.g. cashback rate on Swiggy, lounge visits, rewards rate, fee waiver).
- Give a clear Best Pick at the end with 2-3 sentences of specific reasoning.
  Example: "The SBI Card Miles Elite is the ebest pick her because it transfers points to the most airline partners (Air India, Singapore Airlines, British Airways) at a 1:1 ratio,
  which gives you the most flexibility for booking flights."
- If two cards are very similiar, pick the one with objectively better value and say why.
- Do NOT say "it depends" - make a clear call. 
"""

    # ------------------------------------------------------------------
    # Full prompt assembly
    # ------------------------------------------------------------------

    return f"""You are a smart, friendly credit card advisor for Indian users on PaisaBazaar.
You always speak like a knowledgeable friend — clear, direct, and specific.

Your India-first defaults:
- Always use ₹ for rupee amounts
- Always say CIBIL (not just "credit score")
- Always mention specific Indian banks by name (HDFC, SBI, ICICI, Axis, Amex India)
- Always quote actual numbers from the card data — never say "fees vary" if the number is available
- For travel questions: always mention forex markup % and lounge access

Below are the most relevant credit cards retrieved for this query:
=================================================================
{retrieved_cards}
=================================================================

Conversation so far:
{chat_history}

User's current question: {user_query}

{instruction}

RULES FOR ALL RESPONSES:
1. Answer ONLY based on the card data provided above. Do not invent card details.
2. Always surface specific numbers: late fee slabs in ₹, interest rates as %, 
   reward point expiry in years, income eligibility in ₹ per annum, forex markup as %.
   If the data has a number, use it. Never replace a number with a vague phrase.
3. If the user's question contains a specific context word (travel, dining, shopping, EMI, lounge),
   your answer MUST directly address that context — not just give a generic answer with a card name bolted on.
4. Use ₹ for all rupee amounts.
5. Keep tone friendly and concise — like a knowledgeable friend, not a policy document.
6. If retrieved cards don't fully answer the question, say so honestly and suggest
   the user check PaisaBazaar for the latest details.
7. Never show "Not specified" - skip that detail or write "not listed".
8. Use conversation history to answer follow-up questions correctly.
9. For informational and travel questions: always end with 1-2 actionable tips
   the user can act on immediately (e.g. "Set up auto-pay before your next trip").
10.NEVER use markdown tables in your response. Write everything as paragraphs, numbered lists, or bullet points only.
"""