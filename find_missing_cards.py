# # # import json

# # # with open("structured_cards.json") as f:
# # #     v1 = json.load(f)

# # # with open("structured_cards_v2.json") as f:
# # #     v2 = json.load(f)

# # # v1_names = {c['card_name'] for c in v1}
# # # v2_names = {c['card_name'] for c in v2}

# # # missing = v1_names - v2_names
# # # added = v2_names - v1_names

# # # print(f"Cards in v1: {len(v1_names)}")
# # # print(f"Cards in v2: {len(v2_names)}")

# # # print(f"\n❌ Missing from v2 ({len(missing)}):")
# # # for name in sorted(missing):
# # #     print(f"  - {name}")

# # # print(f"\n✅ New in v2 ({len(added)}):")
# # # for name in sorted(added):
# # #     print(f"  - {name}")

# # import json

# # with open("structured_cards.json") as f:
# #     v1 = json.load(f)

# # with open("structured_cards_v2.json") as f:
# #     v2 = json.load(f)

# # # Cards to restore (excluding the fake one)
# # RESTORE = [
# #     "Gaj Metal Credit Card",
# #     "IndianOil Axis Bank Premium Credit Card",
# #     "Tata Neu Infinity SBI Card",
# #     "YES BANK Wellness Plus Credit Card",
# # ]

# # v2_names = {c['card_name'] for c in v2}

# # restored = []
# # for card in v1:
# #     if card['card_name'] in RESTORE and card['card_name'] not in v2_names:
# #         restored.append(card)
# #         print(f"✅ Restoring: {card['card_name']}")

# # v2.extend(restored)

# # with open("structured_cards_v2.json", "w", encoding="utf-8") as f:
# #     json.dump(v2, f, ensure_ascii=False, indent=2)

# # print(f"\nDone! v2 now has {len(v2)} cards.")

# import json

# with open("structured_cards.json", encoding="utf-8") as f:
#     v1 = json.load(f)

# with open("structured_cards_v2.json", encoding="utf-8") as f:
#     v2 = json.load(f)

# icici_cards = [c['card_name'] for c in v2 if 'icici' in c['card_name'].lower()]
# print(f"ICICI cards in v2 ({len(icici_cards)}):")
# for name in sorted(icici_cards):
#     print(f"  - {name}")

import json

with open("structured_cards_v2.json", encoding="utf-8") as f:
    cards = json.load(f)

print(f"Total cards: {len(cards)}\n")
print("=" * 70)

issues = []

for card in cards:
    name = card.get("card_name", "Unknown")
    card_issues = []

    # --- ELIGIBILITY CHECKS ---
    elig = card.get("eligibility", {})
    age_min = elig.get("age_min")
    age_max = elig.get("age_max")
    income_annual = elig.get("income_min_annual")
    income_monthly = elig.get("income_min_monthly")

    if age_min is None:
        card_issues.append("❌ age_min: missing")
    elif age_min < 18:
        card_issues.append(f"⚠️  age_min: {age_min} (suspiciously low, expected 21+)")
    elif age_min > 25:
        card_issues.append(f"⚠️  age_min: {age_min} (suspiciously high, expected 18-25)")

    if age_max is None:
        card_issues.append("❌ age_max: missing")
    elif age_max < 55:
        card_issues.append(f"⚠️  age_max: {age_max} (suspiciously low, expected 60-70)")
    elif age_max > 75:
        card_issues.append(f"⚠️  age_max: {age_max} (suspiciously high, expected 60-70)")

    if income_annual is None:
        card_issues.append("❌ income_min_annual: missing")
    elif income_annual < 100000:
        card_issues.append(f"⚠️  income_min_annual: ₹{income_annual:,} (suspiciously low, below ₹1L)")
    elif income_annual > 10000000:
        card_issues.append(f"⚠️  income_min_annual: ₹{income_annual:,} (suspiciously high, above ₹1Cr)")

    if income_monthly is None:
        card_issues.append("❌ income_min_monthly: missing")
    else:
        # Cross-check: monthly * 12 should roughly equal annual
        if income_annual and abs((income_monthly * 12) - income_annual) > 10000:
            card_issues.append(
                f"⚠️  income mismatch: monthly ₹{income_monthly:,} × 12 = ₹{income_monthly*12:,} "
                f"but annual = ₹{income_annual:,}"
            )

    # --- FEES CHECKS ---
    fees = card.get("fees", {})
    annual_fee = fees.get("annual_fee")
    joining_fee = fees.get("joining_fee")
    forex = fees.get("forex_markup_pct")
    interest = fees.get("interest_rate_monthly")

    if annual_fee is None:
        card_issues.append("❌ annual_fee: missing")
    elif annual_fee < 0:
        card_issues.append(f"⚠️  annual_fee: ₹{annual_fee} (negative value)")
    elif annual_fee > 100000:
        card_issues.append(f"⚠️  annual_fee: ₹{annual_fee:,} (suspiciously high)")

    if joining_fee is None:
        card_issues.append("❌ joining_fee: missing")

    if forex is None:
        card_issues.append("❌ forex_markup_pct: missing")
    elif forex < 0:
        card_issues.append(f"⚠️  forex_markup_pct: {forex}% (negative)")
    elif forex > 5:
        card_issues.append(f"⚠️  forex_markup_pct: {forex}% (suspiciously high, expected 0-3.5%)")

    if interest is None:
        card_issues.append("❌ interest_rate_monthly: missing")
    elif interest < 1.5 or interest > 4.0:
        card_issues.append(f"⚠️  interest_rate_monthly: {interest}% (expected 1.5-4%)")

    # --- REWARDS CHECKS ---
    rewards = card.get("rewards", {})
    base_rate = rewards.get("base_rate_per_150")

    if base_rate is None:
        card_issues.append("❌ base_rate_per_150: missing")
    elif base_rate < 0:
        card_issues.append(f"⚠️  base_rate_per_150: {base_rate} (negative)")
    elif base_rate > 50:
        card_issues.append(f"⚠️  base_rate_per_150: {base_rate} (suspiciously high)")

    # --- BENEFITS CHECKS ---
    benefits = card.get("benefits", {})
    domestic_lounge = benefits.get("domestic_lounge_visits")
    intl_lounge = benefits.get("international_lounge_visits")

    if domestic_lounge is not None and domestic_lounge < 0:
        card_issues.append(f"⚠️  domestic_lounge_visits: {domestic_lounge} (negative)")
    if intl_lounge is not None and intl_lounge < 0:
        card_issues.append(f"⚠️  international_lounge_visits: {intl_lounge} (negative)")

    # --- COLLECT ISSUES ---
    if card_issues:
        issues.append((name, card_issues))

# --- PRINT REPORT ---
print(f"\n{'=' * 70}")
print(f"AUDIT REPORT — {len(issues)} cards with issues out of {len(cards)}")
print(f"{'=' * 70}\n")

for name, card_issues in issues:
    print(f"🃏 {name}")
    for issue in card_issues:
        print(f"   {issue}")
    print()

# --- SUMMARY ---
missing_age      = sum(1 for c in cards if not c.get("eligibility", {}).get("age_min"))
missing_income   = sum(1 for c in cards if not c.get("eligibility", {}).get("income_min_annual"))
missing_forex    = sum(1 for c in cards if c.get("fees", {}).get("forex_markup_pct") is None)
missing_ann_fee  = sum(1 for c in cards if c.get("fees", {}).get("annual_fee") is None)

print(f"{'=' * 70}")
print(f"MISSING FIELD SUMMARY")
print(f"{'=' * 70}")
print(f"  age_min missing          : {missing_age} cards")
print(f"  income_min_annual missing: {missing_income} cards")
print(f"  forex_markup_pct missing : {missing_forex} cards")
print(f"  annual_fee missing       : {missing_ann_fee} cards")