import pandas as pd
import os
import time
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from rag_engine import build_vectorstore, retrieve_relevant_cards
from prompt_engine import classify_intent, build_prompt 
load_dotenv()

# ---CONFIG-------------------------------------------------------------------
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
DATA_FILE = "cards_with_benefits_merged_final.json"
QUESTIONS_FILE = "credit_card_queries_5000_dataset.csv"
RESULTS_FILE = "eval_results_mergedfile.csv"
QUERY_COL = "query"
CATEGORY_COL = "category"

# Categories to re-run even if already done (because prompt changed for these)
RERUN_CATEGORIES = ["fees", "eligibility", "rewards", "basics"]

# ---Load already done questions to resume------------------------------------
if os.path.exists(RESULTS_FILE):
    done_df = pd.read_csv(RESULTS_FILE)
    done_queries = set(done_df['query'].tolist())
    print(f"Resuming... {len(done_queries)} questions already done.")
else:
    done_df = pd.DataFrame()
    done_queries = set()
    print("Starting fresh...")

# ---Build vectorstore--------------------------------------------------------
vectorstore, total_cards = build_vectorstore(DATA_FILE)
print(f"Vector Store ready with {total_cards} cards\n")

# ---Init LLM-----------------------------------------------------------------
llm = ChatOpenAI(
    model="gpt-4o-mini",
    api_key=os.getenv("OPENAI_API_KEY"),
    temperature=0.4,
)

# ---Load question csv--------------------------------------------------------
df = pd.read_csv(QUESTIONS_FILE)
total = len(df)
results = []

# ---Loop through questions---------------------------------------------------
for i, row in df.iterrows():
    query = row[QUERY_COL]
    category = row[CATEGORY_COL]

    # ✅ Skip if already done AND not in rerun categories
    if query in done_queries and category not in RERUN_CATEGORIES:
        print(f"[{i+1}/{total}] Skipping: {str(query)[:50]}")
        continue

    print(f"[{i+1}/{total}] [{category}] {str(query)[:60]}...")

    while True:
        try:
            retrieved_cards = retrieve_relevant_cards(vectorstore, query, k=5)
            full_prompt = build_prompt(retrieved_cards, query, chat_history="")
            response = llm.invoke(full_prompt)
            reply = response.content

            results.append({
                "query": query,
                "category": category,
                "answer": reply,
                "status": "success"
            })
            break

        except Exception as e:
            if "429" in str(e) or "quota" in str(e).lower():
                print(f"Rate limit hit. Sleeping 60 seconds...")
                time.sleep(60)
            else:
                print(f"Error: {e}")
                results.append({
                    "query": query,
                    "category": category,
                    "answer": None,
                    "status": f"error: {str(e)}"
                })
                break

    # ---Save after every question so nothing is lost-------------------------
    if results:
        new_df = pd.DataFrame(results)
        if not done_df.empty and 'query' in done_df.columns:
            updated_done_df = done_df[~done_df['query'].isin(new_df['query'])]
            all_results = pd.concat([updated_done_df, new_df], ignore_index=True)
        else:
            all_results = new_df
        all_results.to_csv(RESULTS_FILE, index=False)


    time.sleep(4)

# ---Final Summary------------------------------------------------------------
final_df = pd.read_csv(RESULTS_FILE)
success = len(final_df[final_df['status'] == 'success'])
print(f"\nDone for today!")
print(f"   Total done so far : {len(final_df)}/{total}")
print(f"   Successful        : {success}")
print(f"   Failed            : {len(final_df) - success}")