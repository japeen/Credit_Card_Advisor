import json

with open("structured_cards.json") as f:
    cards = json.load(f)

important_fields = [
    "late_payment_fee", "interest_rate", "forex_markup",
    "reward_expiry_years", "airline_transfer_partners",
    "transfer_ratio", "lounge_visits_per_year", "eligibility_income"
]

for field in important_fields:
    filled = sum(1 for c in cards if c.get(field) not in (None, "", [], {}))
    print(f"{field}: {filled}/{len(cards)} cards have this")