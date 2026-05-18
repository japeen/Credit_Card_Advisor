import json
import os
from typing import List
import time
import numpy as np
# import cohere
from openai import OpenAI
import faiss as faisslib
import logging
# from langchain_community.vectorstores import FAISS
# from langchain_cohere import CohereEmbeddings
# from langchain_core.documents import Document

#---Model used for embeddings-------------------------------
# EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
logging.basicConfig(
    level = logging.INFO,
    format = "%(asctime)s %(levelname)s %(message)s"
)
#---How many cards to retireve per query---------------------
TOP_K=10
RELEVANCE_THRESHOLD = 0.30

def load_cards(filepath: str) -> List[dict]:
    """Load card data from a .json or .csv file and return a list of dicts."""
    ext = os.path.splitext(filepath)[1].lower()

    if ext ==".json":
        with open (filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        #support both a list of cards or a dict with a key containing the list
        if isinstance(data, list):
            return data
        #if it's a dict try to find a list inside
        for v in data.values():
            if isinstance(v ,list):
                return v
        raise ValueError("JSON file must contain a list of  card objects.")
        
    elif ext == ".csv":
        import csv
        rows = []
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(dict(row))
        return rows
    
    else:
        raise ValueError(f"Unsupported file type: {ext}. Use .json or .csv") 

def card_to_text(card: dict) -> str:
    """
    Convert a card dict intoo a human-readable paragraph.
    This is what gets embedded - so the more descriptive, the better retrieval.
    """
    lines = []

    name = card.get("card_name", card.get("name", "Unknown Card"))
    bank = card.get("bank", "")
    lines.append(f"Card: {name}" + (f" by {bank}" if bank else ""))

    if card.get("annual_fee") is not None:
        lines.append(f"Annual Fee: ₹{card['annual_fee']}")
    
    if card.get("joining_fee") is not None:
        lines.append(f"Joining Fee: ₹{card['joining_fee']}")

    if card.get("reward_rate"):
        lines.append(f"Reward Rate: {card['reward_rate']}")

    if card.get("benefits"):
        benefits = card["benefits"]
        if isinstance(benefits, list):
            lines.append("Benefits: " + "; ".join(benefits))
        else:
            lines.append(f"Benefits: {benefits}")

    if card.get("best_for"):
        best_for = card["best_for"]
        if isinstance(best_for, list):
            lines.append("Best For: " + ", ".join(best_for))
        else:
            lines.append(f"Best For: {best_for}")

    if card.get("cashback_partners"):
        partners = card["cashback_partners"]
        if isinstance(partners, list):
            lines.append("Cashback Partners: " + ", ".join(partners))
        else:
            lines.append(f"Cashback Partners: {partners}")

    if card.get("lounge_access") is not None:
        lines.append(f"Airport Lounge Access: {'Yes' if card['lounge_access'] else 'No'}")

    if card.get("reward_point_value") is not None:
        lines.append(f"Reward Point Value: ₹{card['reward_point_value']} per point")

    if card.get("rewards_redemption"):
        lines.append(f"Redemption: {card['rewards_redemption']}")

    if card.get("welcome_bonus_points"):
        lines.append(f"Welcome Bonus: {card['welcome_bonus_points']} points")

    if card.get("offers"):
        lines.append(f"Current Offers: {card['offers']}")

    if card.get("eligibility_income"):
        lines.append(f"Minimum Annual Income Required: ₹{card['eligibility_income']}")

    if card.get("fuel_surcharge_waiver") is not None:
        lines.append(f"Fuel Surcharge Waiver: {'Yes' if card['fuel_surcharge_waiver'] else 'No'}")

    if card.get("dining_cashback") or card.get("dining_benefits"):
        lines.append(f"Dining Benefits: {card.get('dining_cashback') or card.get('dining_benefits')}")

    if card.get("food_delivery_cashback"):
        lines.append(f"Food Delivery Cashback: {card['food_delivery_cashback']}")

    # Also check inside benefits list for dining keywords
    if card.get("benefits") and isinstance(card["benefits"], list):
        dining_benefits = [b for b in card["benefits"] if any(
            kw in b.lower() for kw in ["dining", "restaurant", "swiggy", "zomato", "food"]
    )]
        if dining_benefits:
            lines.append(f"Dining Highlights: " + "; ".join(dining_benefits))

    #Any extra fields not explicitly handled above
    handled = {
        "card_name", "name", "bank", "annual_fee", "joining_fee", "reward_rate", "benefits", "best_for", "cashback_partners", "lounge_access", "reward_point_value", "rewards_redemption", "welcome_bonus_points", "offers", "eligibility_income", "fuel_surcharge_waiver"
    }

    for key, val in card.items():
        if key not in handled and val not in (None, "",[],{}):
            lines.append(f"{key.replace('_', ' ').title()}: {val}")

    return "\n".join(lines)
def card_to_short_text(full_text: str) -> str:
    """Keep only the first 8 lines of each card for the prompt."""
    lines = full_text.strip().split("\n")
    return "\n".join(lines[:5])

def build_vectorstore(filepath: str):
    """
    Full pipeline:
        1. Load cards from the file.
        2. Convert each card to text.
        3. Embed with Cohere API in batches.
        4. Store in FAISS (in memory).
    Returns the FAISS vectorstore.
    """
    cards = load_cards(filepath)

    if not cards:
        raise ValueError("No cards found in the data file!")

    texts = [card_to_text(card) for card in cards]
    
    co = OpenAI(
        api_key=os.getenv("NVIDIA_API_KEY"),
        base_url="https://integrate.api.nvidia.com/v1"
    )

    
    # Embed in batches of 50 to avoid rate limit
    all_embeddings = []
    batch_size = 20
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i+batch_size]
        response = co.embeddings.create(
            input = batch,
            model = "nvidia/nv-embedqa-e5-v5",
            extra_body={"input_type": "passage", "truncate": "END"}
        )
        all_embeddings.extend([r.embedding for r in response.data])
        # print(f"Batch done. Sleeping 15s to avoid rate limit...")
        # time.sleep(15)

    embeddings_matrix = np.array(all_embeddings).astype("float32")
    faisslib.normalize_L2(embeddings_matrix)

    dim = embeddings_matrix.shape[1]
    index = faisslib.IndexFlatIP(dim)
    index.add(embeddings_matrix)

    return (index, texts, co), len(cards)

# def retrieve_relevant_cards(vectorstore, query: str, k: int = TOP_K) -> str:
    # index, texts, co = vectorstore
    # response = co.embeddings.create(
    #     input=[query],
    #     model="nvidia/nv-embedqa-e5-v5",
    #     extra_body={"input_type": "passage", "truncate": "END"}
    #     # input_type="search_query"
    # )
    # query_vec = np.array([response.data[0].embedding]).astype("float32")
    # faisslib.normalize_L2(query_vec)
    
    # scores, indices = index.search(query_vec, k)
    # retrieved = []

    # for i, (idx, score) in enumerate(zip(indices[0], scores[0]), 1):
    #     logging.info(f"Card {i} | Similarity = {score:.4f}")

    #     if score >= RELEVANCE_THRESHOLD: 
    #         retrieved.append(f"---Card {i}---\n{texts[idx]}")
    
    # #Always returnn atleast 1 result
    # if not retrieved:
    #     idx = indices[0][0]
    #     retrieved.append(f"---Card 1---\n{texts[idx]}")

    # return "\n\n".join(retrieved)


def retrieve_relevant_cards(vectorstore, query: str, k: int = TOP_K) -> str:
    index, texts, co = vectorstore

    response = co.embeddings.create(
        input=[query],
        model="nvidia/nv-embedqa-e5-v5",
        extra_body={"input_type": "query", "truncate": "END"}  # ✅ fix input_type too
    )

    query_vec = np.array([response.data[0].embedding]).astype("float32")
    faisslib.normalize_L2(query_vec)

    # Search ALL cards (pass len(texts) as k)
    scores, indices = index.search(query_vec, len(texts))

    retrieved = []
    for i, (idx, score) in enumerate(zip(indices[0], scores[0]), 1):
        logging.info(f"Card {i} | Score = {score:.4f} | {texts[idx][:40]}")

        if score >= RELEVANCE_THRESHOLD:
            retrieved.append(f"---Card {i}---\n{card_to_short_text(texts[idx])}")

    MAX_CARDS_IN_PROMPT = 5
    if len(retrieved) > MAX_CARDS_IN_PROMPT:
        logging.warning(f"Too many cards ({len(retrieved)}), trimming to top {MAX_CARDS_IN_PROMPT}")
        retrieved = retrieved[:MAX_CARDS_IN_PROMPT]


    # Fallback: always return at least 1 card
    if not retrieved:
        idx = indices[0][0]
        retrieved.append(f"---Card {i}---\n{card_to_short_text(texts[idx])}")

    logging.info(f"Returning {len(retrieved)} cards for query: '{query}'")
    return "\n\n".join(retrieved)