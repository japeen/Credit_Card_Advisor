import streamlit as st
from langchain_groq import ChatGroq
# from langchain.memory import ConversationBufferWindowMemory
# from langchain.schema import HumanMessage, AIMessage
from dotenv import load_dotenv
from prompt_engine import build_prompt
import os
load_dotenv()
from openai import OpenAI
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
# DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

from rag_engine import build_vectorstore, retrieve_relevant_cards, TOP_K

#---CONFIG---------------------------------------------------------------------
PAGE_TITLE = "💳 Card Advisor"
# DEFAULT_DATA_FILE = "cards_data.json"
DEFAULT_MODEL = "llama-3.3-70b-versatile"
MEMORY_WINDOW = 6    #how many past conversation turns to remember
# TOP_K_RETRIEVAL = 1  #how many cards to retrieve from FAISS pe query

#---BUILD VECTORSTORE (cached per session)

@st.cache_resource(show_spinner = False)
def get_vectorstore(data_file: str):
    """Build FAISS vectorstore once and cache it for the  session."""
    return build_vectorstore(data_file)


#---STREAMLIT PAGE CONFIG------------------------------------------------------
st.set_page_config(
    page_title = PAGE_TITLE,
    page_icon="💳",
    layout="centered",
)

#---CUSTOM CSS-------------------------------------------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;700;800&family=DM+Sans:wght@300;400;500&display=swap');

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    h1, h2, h3{
        font-family:'Syne', sans-serif !important;
        font-weight: 800;
    }
    .stChatMessage {
        border-radius: 16px;
        padding: 4px 8px;
    }

    .status-bar {
        background: linear-gradient(135deg, #0f0f0f, #1a1a2e);
        color: #a0a0b0;
        padding: 8px 16px;
        border-radius: 10px;
        font-size: 0.78rem;
        margin-bottom: 12px;
        border: 1px solid #2a2a3e;
        font-family: 'DM Sans', monospace; 
    }

    .status-bar span{
        color: #7effa0;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html = True)

# #---SIDEBAR-------------------------------------------------------------
# with st.sidebar:
#     st.markdown("## ⚙️ Settings")

#     top_k = st.slider(
#         "Cards retrieved per query",
#         min_value=3, max_value=10, value=TOP_K_RETRIEVAL,
#         help="Higher = more context for AI but slightly slower"
#     )

#     st.divider()
#     st.markdown("**💬 Quick Prompts**")
#     quick_prompts=[
#         "Best card for Swiggy?",
#         "Which cards give lounge access?",
#         "No annual fee cards?",
#         "Best for fuel + dining?",
#         "I have 20,000  rewards points on SBI SimplyCLICK, what are they worth?",
#         "Compare HDFC Millenia vs Axis ACE",
#     ]
#     for qp  in quick_prompts:
#         if st.button(qp, use_container_width = True):
#             st.session_state.pending_prompt = qp

# st.divider()
# if st.button("🗑️ Clear Chat", use_container_width=True):
#     st.session_state.messages = []
#     st.session_state.memory = ConversationBufferWindowMemory(k=MEMORY_WINDOW)
#     st.rerun()

# st.caption("RAG · FAISS · LangChain · Groq")
data_file = "cards_with_benefits_merged_final.json"

#---MAIN AREA - HEADER--------------------------------------------------
st.title("💳 Card Advisor")
# st.caption("Powered by Rag - searches your card ddatabse, then answeers with ai")

#---VALIDATE INPUTS-------------------------------------------------------
# import os

if not GROQ_API_KEY:
    st.error("❌ Groq API key not found. Add it to your .env file.")
    st.stop()
if not os.path.exists(data_file):
    st.error(f"❌ File not found: '{data_file}'\n\nMake sure it's in the same folder as 'app.py'.")
    st.stop()


#---BUILD VECTORSTORE (with loading indiactor)

with st.spinner("🔍 Building search index from your card data... (~5-10 seconds, once per session)"):
    try:
        vectorstore, total_cards = get_vectorstore(data_file)
    except Exception as e:
        st.error(f"❌ Failed to build index: {e}")
        st.stop()
    
#Status bar showing index is ready
# st.markdown(
#     f'<div class="status-bar">✅ Index ready - <span>{total_cards} cards</span> loaded · '
#     f'Model: <span>{"llama-3.3-70b-versatile"}</span> · '
#     f'Retrieving top <span>{5}</span> cards per query</div>',
#     unsafe_allow_html = True
# )

#---SESSION STATE INIT-----------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []
# if "memory" not in st.session_state:
#     st.session_state.memory = ConversationBufferWindowMemory(k=MEMORY_WINDOW)

#---DISPLAY CHAT HISTORY-------------------------------------------------------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

#---HANDLE INPUT----------------------------------------------------
if "pending_prompt" in st.session_state:
    user_input = st.session_state.pop("pending_prompt")
else:
    user_input = st.chat_input("Ask about credit cards... e.g. 'Best card for Swiggy with 20k reward points'")


#---RAG PIPELINE + GROQ RESPONSE---------------------------------------
if user_input:
    #Show user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Searching cards and thinking..."):
            try:
                #---Step 1: Build contextual retrieval query---

                history = st.session_state.messages[-4:]

                # Build chat_history string for the prompt
                chat_history = ""
                for m in history:
                    role = "User" if m["role"] == "user" else "Assistant"
                    chat_history += f"{role}: {m['content']}\n"

                # Build contextual query for retrieval (includes history for better results)
                context_query = chat_history + f"\nCurrent User Question: {user_input}"

                retrieved_cards = retrieve_relevant_cards(vectorstore, context_query, k=TOP_K)

                # REMOVED: st.write(retrieved_cards)  ← this was the debug line dumping raw data

                full_prompt = build_prompt(retrieved_cards, user_input, chat_history)

                #---Step 4: Call Groq via Langchain----------
                llm = ChatGroq(
                    api_key=GROQ_API_KEY,
                    model= "llama-3.3-70b-versatile",
                    temperature = 0.4,
                    max_tokens=2048,
                )
                response = llm.invoke(full_prompt)
                reply = response.content

            except Exception as e:
                reply = f"⚠️ Error: {str(e)}\n\nCheck your Groq API key and internet connection."

        st.markdown(reply)

    #Save to session messages
    st.session_state.messages.append({"role": "assistant", "content": reply})

    #Save to langchain memory
    # st.session_state.memory.chat_memory.add_user_message(user_input)
    # st.session_state.memory.chat_memory.add_ai_message(reply)