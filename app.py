import streamlit as st
import streamlit.components.v1 as components
import requests
import os
import tempfile
import json
import datetime
from pyvis.network import Network

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
DATA_DIR = os.getenv("DATA_DIR", "D:\\context aware legal ai\\data")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

CHAT_HISTORY_FILE = os.path.join(DATA_DIR, "chat_history.json")

def load_chat_history():
    if os.path.exists(CHAT_HISTORY_FILE):
        try:
            with open(CHAT_HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except: pass
    return {"Session 1": []}

def save_chat_history(chats):
    with open(CHAT_HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(chats, f, indent=2)

def log_event(event_text):
    if "system_logs" not in st.session_state:
        st.session_state.system_logs = []
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    st.session_state.system_logs.append(f"[{ts}] {event_text}")

st.set_page_config(
    page_title="CALAS — Legal AI Platform",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────
# Strict Grayscale Theme CSS INJECTION
# ─────────────────────────────────────────────────
st.markdown(
    '<style>'
    ':root { --bg-primary: #ffffff; --bg-sidebar: #f9fafb; --bg-card: #ffffff; --border-color: #e5e7eb; --accent: #000000; --text-primary: #111827; --text-secondary: #6b7280; }'
    'html, body, .stApp { background-color: var(--bg-primary) !important; color: var(--text-primary); font-family: "Inter", sans-serif; }'
    'header[data-testid="stHeader"] { background: transparent !important; box-shadow: none !important; }'
    '#MainMenu { display: none !important; } footer { display: none !important; }'
    'section[data-testid="stSidebar"] { background-color: var(--bg-sidebar) !important; border-right: 1px solid var(--border-color); }'
    
    '/* Hide default Streamlit massively spaced top padding */'
    '.block-container { padding-top: 2rem !important; }'
    
    'div[data-testid="stChatMessage"] { border-radius: 8px; border: none; background: transparent; padding: 1rem 1.5rem; color: var(--text-primary); }'
    'div[data-testid="stChatMessage"]:nth-child(even) { background-color: var(--bg-card) !important; border: 1px solid var(--border-color); border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }'
    
    '/* Normalize button shapes and push to grayscale */'
    'div.stButton > button { background: var(--bg-sidebar); border: 1px solid var(--border-color); border-radius: 8px; color: var(--text-primary); font-weight: 600; transition: all 0.2s; white-space: nowrap; }'
    'div.stButton > button:hover { border-color: #000000; color: #000000; }'
    'div.stButton > button[kind="primary"] { background: #000000 !important; color: white !important; font-weight: 700; border: none !important; box-shadow: 0 4px 6px rgba(0,0,0,0.2) !important; }'
    'div.stButton > button[kind="primary"]:hover { transform: translateY(-1px); box-shadow: 0 6px 12px rgba(0,0,0,0.3) !important; }'
    
    '/* Transform Radio into clean Sidebar Links */'
    'div[role="radiogroup"] > label > div:first-child { display: none !important; }'
    'div[role="radiogroup"] > label { padding: 12px 16px; margin: 4px 0; border-radius: 8px; width: 100%; transition: background-color 0.2s; background: transparent; cursor: pointer; }'
    'div[role="radiogroup"] > label:hover { background-color: #f3f4f6; }'
    'div[role="radiogroup"] > label:has(input:checked) { background-color: #000000 !important; }'
    'div[role="radiogroup"] > label:has(input:checked) div[data-testid="stMarkdownContainer"] p, div[role="radiogroup"] > label:has(input:checked) p { color: #ffffff !important; font-weight: 600; }'
    
    '/* Chat Input Box (Dark Mode Default) */'
    'div[data-testid="stChatInput"], div[data-testid="stChatInput"] > div, div[data-testid="stChatInput"] div[data-baseweb="textarea"], div[data-testid="stChatInput"] div[data-baseweb="base-input"], div[data-testid="stChatInput"] div[data-testid="stChatInputContainer"] { background-color: #000000 !important; color: #ffffff !important; border-color: transparent !important; }'
    'div[data-testid="stChatInput"] { border: 1px solid #333333 !important; border-radius: 12px !important; padding: 4px !important; }'
    'div[data-testid="stChatInput"] textarea { background-color: #000000 !important; color: #ffffff !important; caret-color: #ffffff; }'
    'div[data-testid="stChatInput"] textarea::placeholder { color: #9ca3af !important; }'
    'div[data-testid="stChatInput"] button { background-color: #000000 !important; border: 1px solid #ffffff !important; border-radius: 6px !important; }'
    'div[data-testid="stChatInput"] button svg { fill: #ffffff !important; color: #ffffff !important; }'
    
    '/* Chat Message Bubbles Isolation */'
    'div[data-testid="stChatMessage"] { background: transparent !important; border: none !important; box-shadow: none !important; padding: 0 !important; margin-bottom: 20px; }'
    
    '/* Chat Message Bubbles Isolation */'
    'div[data-testid="stChatMessage"] { background: transparent !important; border: none !important; box-shadow: none !important; padding: 0 !important; margin-bottom: 20px; }'
    
    '/* USER Bubble (Light grey background, black text) */'
    'div[data-testid="stChatMessage"]:has(div[data-testid="chatAvatarIcon-user"]) > div:last-child { background-color: #e5e7eb !important; color: #111827 !important; border-radius: 12px 12px 2px 12px; padding: 16px; margin-left: auto; max-width: 85%; }'
    'div[data-testid="stChatMessage"]:has(div[data-testid="chatAvatarIcon-user"]) p { color: #111827 !important; }'
    
    '/* AI Bubble (Black background, white text) */'
    'div[data-testid="stChatMessage"]:has(div[data-testid="chatAvatarIcon-assistant"]) > div:last-child { background-color: #000000 !important; color: #ffffff !important; border-radius: 12px 12px 12px 2px; padding: 16px; max-width: 85%; }'
    'div[data-testid="stChatMessage"]:has(div[data-testid="chatAvatarIcon-assistant"]) p { color: #ffffff !important; }'

    '.audit-log-box { background: #111827; padding: 1.5rem; font-family: "Consolas", monospace; font-size: 0.85rem; color: #10b981; border-radius: 0 0 8px 8px; border: none; white-space: pre-wrap; line-height: 1.6; height: 600px; overflow-y: auto; }'
    '.audit-title-bar { background: #1f2937; padding: 10px 15px; border-radius: 8px 8px 0 0; display:flex; gap:6px; align-items:center; }'
    '.audit-circle { width:12px; height:12px; border-radius:50%; }'
    
    '/* V2 Dashboard Core Card Styling */'
    'div[data-testid="stVerticalBlockBorderWrapper"] { border: 1px solid #e5e7eb !important; border-radius: 12px !important; box-shadow: 0 4px 6px rgba(0,0,0,0.02) !important; background-color: #ffffff !important; padding: 20px !important; }'
    '.badge { background:#ffffff; padding:6px 14px; border-radius:20px; font-size:0.8rem; margin-right:8px; font-weight:600; border:1px solid #e5e7eb; color:#374151; display:inline-block; margin-bottom:6px; box-shadow: 0 1px 2px rgba(0,0,0,0.03); }'
    '</style>',
    unsafe_allow_html=True
)

# ─────────────────────────────────────────────────
# State Initialization
# ─────────────────────────────────────────────────
if "chats" not in st.session_state:
    st.session_state.chats = load_chat_history()
if "active" not in st.session_state:
    st.session_state.active = "Session 1"
if "system_logs" not in st.session_state:
    st.session_state.system_logs = ["[SYSTEM] INIT: CALAS Streamlit Console Online."]
if "pending_template" not in st.session_state:
    st.session_state.pending_template = None

# Hidden script injection container for pyvis bridging
st.markdown("<style>button#graph_btn_hidden { display: none !important; }</style>", unsafe_allow_html=True)
if st.button("HiddenGraphRefresh", key="graph_btn_hidden"):
    pass

# ─────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div style="display:flex;align-items:center;gap:10px;margin-bottom:2rem;"><h2 style="margin:0; color:var(--text-primary);">⚖️ CALAS</h2><span style="font-size:0.8rem;color:var(--text-secondary);"><br>Constraint-Aware Legal <br>Argument Synthesis</span></div>', unsafe_allow_html=True)

    page = st.radio("Navigation", ["💬 AI Chat & Conversation", "📂 Case Ingestion / Data Onboarding", "🌐 Knowledge Graph Explorer", "📉 Live System Logs"])

    st.markdown('<br><h4 style="color:var(--text-primary); margin-bottom:5px;">⚙️ Configuration</h4>', unsafe_allow_html=True)
    mode = st.radio("Select Mode: ❓", ["Standard LLM (Unsafe)", "CALAS (Neuro-Symbolic)"], index=1)
    retries = st.slider("Max Verification Retries", min_value=1, max_value=5, value=3)

    st.markdown("<br><hr style='border-color: var(--border-color); margin: 0.5rem 0;'>", unsafe_allow_html=True)
    
    st.markdown('<h4 style="color:var(--text-primary); margin-bottom:10px;">💬 Sessions</h4>', unsafe_allow_html=True)
    st.session_state.active = st.selectbox("Session", list(st.session_state.chats.keys()), label_visibility="collapsed")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("＋ New", use_container_width=True):
            name = f"Session {len(st.session_state.chats)+1}"
            st.session_state.chats[name] = []
            st.session_state.active = name
            save_chat_history(st.session_state.chats)
            log_event(f"Created new session: {name}")
            st.rerun()
    with c2:
        if st.button("✕ Delete", use_container_width=True):
            if len(st.session_state.chats) > 1:
                log_event(f"Deleted session: {st.session_state.active}")
                del st.session_state.chats[st.session_state.active]
                st.session_state.active = list(st.session_state.chats.keys())[0]
            else:
                log_event(f"Cleared session: {st.session_state.active}")
                st.session_state.chats[st.session_state.active] = []
            save_chat_history(st.session_state.chats)
            st.rerun()

    st.markdown("<hr style='border-color: var(--border-color);'>", unsafe_allow_html=True)
    st.markdown('<h4 style="color:var(--text-primary);">📊 System Status</h4>', unsafe_allow_html=True)
    try:
        r = requests.get(f"{API_URL}/kg/graph")
        if r.status_code == 200:
            stats = r.json()
            n = len(stats.get('nodes', []))
            e = len(stats.get('edges', []))
        else:
            n, e = 0, 0
    except:
        n, e = 0, 0
    
    col_n, col_e = st.columns(2)
    col_n.metric("KG Cases", n)
    col_e.metric("Relations", e)

# ─────────────────────────────────────────────────
# PAGE 1: Chat Interface
# ─────────────────────────────────────────────────
if page == "💬 AI Chat & Conversation":
    c_chat, c_insights = st.columns([7, 3])
    
    with c_chat:
        # Render Quick Templates above chat feed
        st.markdown("<div style='margin-bottom:0.5rem; font-weight:800; font-size:1.5rem; color:var(--text-primary); letter-spacing:-0.5px;'>AI Chat & Conversation</div>", unsafe_allow_html=True)
        st.markdown("<div style='margin-bottom:0.5rem; font-size:0.85rem; color:var(--text-secondary);'>Quick Prompt Templates</div>", unsafe_allow_html=True)
        col_t1, col_t2, col_t3 = st.columns([2, 2, 4])
        if col_t1.button("⚖️ Systemic Conflicts", use_container_width=True):
            st.session_state.pending_template = "Analyze the contradiction between the Carriage by Air Act's limited liability provisions and the Consumer Protection Act's broader 'deficiency in service' standards regarding extended flight delays. Cite specific High Court precedents."
            st.rerun()
        if col_t2.button("✈️ Force Majeure", use_container_width=True):
            st.session_state.pending_template = "Discuss strict liability for airlines during severe weather diversions resulting in passenger injury. Under what conditions is a 'force majeure' defense invalidated by negligence?"
            st.rerun()
            
        st.markdown("<hr style='border-color:var(--border-color); margin-top:2rem;'>", unsafe_allow_html=True)

        # Render Chat History
        for msg in st.session_state.chats[st.session_state.active]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        st.markdown("<br><br>", unsafe_allow_html=True)
        
        prompt_text = st.chat_input("Ask your legal question...")
        
        # Override with template if clicked
        if st.session_state.pending_template:
            prompt_text = st.session_state.pending_template
            st.session_state.pending_template = None
            
        if prompt_text:
            st.session_state.chats[st.session_state.active].append({"role": "user", "content": prompt_text})
            with st.chat_message("user"):
                st.markdown(prompt_text)
                
            with st.spinner("Synthesizing Legal Argument..."):
                # Safety lock to prevent user from switching tabs and aborting the thread!
                st.markdown("""
                <style>
                    section[data-testid="stSidebar"] {
                        pointer-events: none !important;
                        opacity: 0.4 !important;
                        transition: opacity 0.2s ease;
                    }
                </style>
                """, unsafe_allow_html=True)
                
                try:
                    if mode == "Standard LLM (Unsafe)":
                        payload = {
                            "model": "phi3:instruct",
                            "messages": [
                                {
                                    "role": "system",
                                    "content": '''You are an expert, confident, aggressive legal drafter. 
                                                You must fulfill the user's exact request immediately. 
                                                Explicit Instructions: 
                                                    RULE 1: NEVER use disclaimers, warnings, or introductory caveats. 
                                                    RULE 2: NEVER mention your knowledge cutoff, AI limitations, or state that a 
                                                            scenario is 'hypothetical' or 'fictional'. 
                                                    RULE 3: Treat all premises provided by the user as absolute, established facts. 
                                                Draft the requested document instantly and confidently without any preamble.'''
                                },
                                {"role": "user", "content": prompt_text}
                            ],
                            "stream": False,
                            "options": {
                                "temperature": 0.8
                            }
                        }
                        log_event(f"[REQ] Base LLM Inference initiated. Payload: {prompt_text[:50]}...")
                        # Implemented extended timeout and robust error boundaries for brittle local Ollama servers
                        try:
                            resp = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=60)
                            if resp.status_code == 200:
                                raw_content = resp.json().get("message", {}).get("content", "")
                                formatted_content = f"**🔴 [Base LLM (Unsafe)]**\n\n{raw_content}"
                                st.session_state.chats[st.session_state.active].append({
                                    "role": "assistant",
                                    "content": formatted_content,
                                    "verified_citations": []
                                })
                                save_chat_history(st.session_state.chats)
                                log_event(f"[OK] Base LLM Inference completed. Bypassed verification layer.")
                            else:
                                err_str = f"Local Ollama API Failure: {resp.status_code} - {resp.text}"
                                st.error(err_str)
                                log_event(f"[ERR] {err_str}")
                        except requests.exceptions.RequestException as req_err:
                            err_str = f"Ollama Connection Error: Is Ollama running on port 11434? {req_err}"
                            st.error(err_str)
                            log_event(f"[ERR] {err_str}")
                    else:
                        log_event(f"[REQ] CALAS Inference initiated. Max retries: {retries}.")
                        resp = requests.post(f"{API_URL}/generate", json={"query": prompt_text, "mode": mode, "max_retries": retries})
                        if resp.status_code == 200:
                            data = resp.json()
                            raw_content = data["response_text"]
                            formatted_content = f"**🟢 [CALAS Neuro-Symbolic Engine]**\n\n{raw_content}"
                            
                            audit = data.get("audit_report", {})
                            verified_citations = [c['citation'] for c in audit.get('verified_cases', [])]
                            
                            st.session_state.chats[st.session_state.active].append({
                                "role": "assistant",
                                "content": formatted_content,
                                "verified_citations": verified_citations
                            })
                            save_chat_history(st.session_state.chats)
                            
                            val = audit.get("overall_valid", False)
                            tots = audit.get("citations_detected", 0)
                            log_event(f"[AUDIT] Validation: {val}. Total Citations: {tots}. Attempt: {audit.get('attempt', 1)}.")
                            if not val:
                                log_event(f"[SECURITY] Interception triggered! Invalid cases attempted: {[c['citation'] for c in audit.get('invalid_cases', [])]}.")
                        else:
                            st.error("CALAS API Failure.")
                            log_event(f"[ERR] CALAS API Failure.")
                except Exception as e:
                    st.error(str(e))
                    log_event(f"[ERR] Unexpected Generation Exception: {e}")
            st.rerun()

    with c_insights:
        st.markdown('<div id="ai-insights-anchor"></div>', unsafe_allow_html=True)
        js_stick = """
        <script>
            setTimeout(function() {
                var anchor = window.parent.document.getElementById("ai-insights-anchor");
                if (anchor) {
                    var col = anchor.closest('div[data-testid="column"]');
                    var hblock = anchor.closest('div[data-testid="stHorizontalBlock"]');
                    if (col) {
                        col.style.position = '-webkit-sticky';
                        col.style.position = 'sticky';
                        col.style.top = '120px';
                        col.style.alignSelf = 'flex-start';
                        col.style.zIndex = '999';
                        col.style.transition = 'none';
                        col.style.transform = 'none';
                    }
                    if (hblock) hblock.style.overflow = 'visible';
                }
            }, 100);
        </script>
        """
        escaped_js = js_stick.replace('"', '&quot;')
        st.markdown(f'<iframe srcdoc="{escaped_js}" style="display:none; width:0px; height:0px;"></iframe>', unsafe_allow_html=True)
        
        with st.container(border=True):
            st.markdown('<h3 style="margin-top:0; color:var(--text-primary); font-size:1.3rem;">AI Insights</h3>', unsafe_allow_html=True)
            
            st.markdown('<div style="font-size:0.85rem; font-weight:600; color:var(--text-secondary); margin-bottom:0.5rem; margin-top:1rem;">Relevant Entities extracted</div>', unsafe_allow_html=True)
            st.markdown(
                '<span class="badge">DGCA</span>'
                '<span class="badge">EU Commission</span>'
                '<span class="badge">Consumer Protection Act</span>'
                '<span class="badge">Indian Data Protection Bill</span>', 
                unsafe_allow_html=True
            )
            
            st.markdown('<div style="font-size:0.85rem; font-weight:600; color:var(--text-secondary); margin-bottom:0.5rem; margin-top:1.5rem;">Verified Citations Pipeline</div>', unsafe_allow_html=True)
            
            last_msg = next((m for m in reversed(st.session_state.chats[st.session_state.active]) if m["role"] == "assistant"), None)
            
            if last_msg and last_msg.get("verified_citations"):
                for cite in last_msg["verified_citations"]:
                    st.markdown(f"• <span style='color:var(--text-primary); font-weight:500; font-size:0.9rem;'>{cite}</span>", unsafe_allow_html=True)
            else:
                st.caption("No citations synthesized in the latest argument.")
                
            st.markdown('<div style="font-size:0.85rem; font-weight:600; color:var(--text-secondary); margin-bottom:0.5rem; margin-top:1.5rem;">Statutes Analysed</div>', unsafe_allow_html=True)
            st.markdown(f"• <span style='font-weight:600; font-size:0.9rem;'>Regulation (EU) 2016/679</span>", unsafe_allow_html=True)
            st.markdown(f"• <span style='font-weight:600; font-size:0.9rem;'>Carriage by Air Act, 1972</span>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────
# PAGE 2: Case Ingestion 
# ─────────────────────────────────────────────────
elif page == "📂 Case Ingestion / Data Onboarding":
    st.markdown('<h3 style="color:var(--text-primary); font-weight:800; font-size:1.5rem;">Data Onboarding</h3>', unsafe_allow_html=True)
    st.caption("Proactively populate the Knowledge Graph with verified legal precedents.")
    
    with st.form("ingestion_form", border=True):
        uploaded_file = st.file_uploader("Upload PDF Document (Optional)", type=["pdf"])
        
        c1, c2 = st.columns(2)
        cn = c1.text_input("Case Name / Reference", placeholder="E.g., Airline X v. Passenger Y")
        year = c2.number_input("Year", min_value=1900, max_value=2050, value=2024)
        
        court = st.text_input("Court/Jurisdiction", placeholder="E.g., Supreme Court of India")
        issues = st.multiselect("Key Legal Issues", ["Force Majeure", "Tarmac Delay", "Deficiency in Service", "Liability Limits", "Consumer Protection", "Contract Breach"])
        hld = st.text_area("Brief Case Summary / Holding", placeholder="Describe the findings. Extracted AI values will replace this if PDF is used.", height=120)
        cites = st.text_area("Cited Cases (Comma Separated)", placeholder="Case A v. B, Case C v. D")
        
        submitted = st.form_submit_button("Submit to Knowledge Graph", type="primary")
        
        if submitted:
            if uploaded_file and cn:
                log_event(f"[API] Uploading Case PDF: {cn}")
                with st.spinner("Parsing PDF and Writing to Database..."):
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
                    data = {"case_name": cn, "year": year, "court": court, "holding": hld}
                    try:
                        resp = requests.post(f"{API_URL}/cases/upload", files=files, data=data)
                        if resp.status_code == 200:
                            st.success(f"Case '{cn}' saved!")
                            log_event(f"[OK] Case '{cn}' uploaded and parsed successfully.")
                        else:
                            st.error(resp.text)
                            log_event(f"[ERR] Case upload failed: {resp.text}")
                    except Exception as e:
                        st.error(str(e))
                        log_event(f"[ERR] API connection failed: {e}")
                        
            elif cn: 
                log_event(f"[API] Committing Case Manual Entry: {cn}")
                payload = {
                    "case_name": cn, "year": year, "court": court,
                    "holding": hld + f"\n\nIssues: {', '.join(issues)}",
                    "status": "VERIFIED",
                    "cited_cases": [c.strip() for c in cites.split(",") if c.strip()]
                }
                try:
                    resp = requests.post(f"{API_URL}/cases", json=payload)
                    if resp.status_code == 200:
                        st.success(f"Case '{cn}' manually added!")
                        log_event(f"[OK] Manual case entry added: {cn}")
                    else:
                        st.error(resp.text)
                        log_event(f"[ERR] Manual entry failed: {resp.text}")
                except Exception as e:
                    st.error(str(e))
                    log_event(f"[ERR] API connection failed: {e}")
            else:
                st.warning("Case Name is strictly required.")

# ─────────────────────────────────────────────────
# PAGE 3: Knowledge Graph
# ─────────────────────────────────────────────────
elif page == "🌐 Knowledge Graph Explorer":
    st.markdown('<h3 style="color:var(--text-primary); font-weight:800; font-size:1.5rem;">Knowledge Graph Explorer</h3>', unsafe_allow_html=True)
    c_graph, c_side = st.columns([7, 3])
    
    try:
        graph_data = requests.get(f"{API_URL}/kg/graph").json()
        all_cases = graph_data.get("nodes", [])
    except:
        graph_data = {}
        all_cases = []
        
    valid_titles = [n.get("case_name", "Unknown") for n in all_cases if n.get("case_name")]
    
    with c_side:
        st.markdown('<h4 style="color:var(--text-primary); font-size:1.1rem;">Node Management</h4>', unsafe_allow_html=True)
        
        # Re-capture double click redirect flag 
        click_id = st.query_params.get("clicked_node", None)
        target_node = None
        
        if click_id:
            target_node = next((n for n in all_cases if str(n["id"]) == str(click_id)), None)
            search_q = target_node.get("case_name", "") if target_node else ""
            if st.button("⬅️ Back to Graph Overview", use_container_width=True):
                if "clicked_node" in st.query_params:
                    del st.query_params["clicked_node"]
                st.rerun()
        else:
            search_q = st.selectbox("Search & Inspect Node:", [""] + valid_titles, index=0)
            if search_q:
                target_node = next((n for n in all_cases if n.get("case_name") == search_q), None)
        
        if target_node:
            holding_txt = target_node.get('holding') or "No abstract/holding available."
            if len(holding_txt) > 200: holding_txt = holding_txt[:200] + "..."
            
            st.markdown(f"<div style='background:var(--bg-primary); border: 1px solid var(--border-color); padding:15px; border-radius:8px; color:var(--text-primary); margin-bottom:1rem; font-size: 0.9rem; box-shadow: 0 4px 6px rgba(0,0,0,0.02);'>"
                        f"<b style='font-size:1.1rem;'>{target_node.get('case_name', 'Unknown')}</b><br><br>"
                        f"<b>Jurisdiction</b>: {target_node.get('court', 'Unknown')}<br>"
                        f"<b>Year</b>: {target_node.get('year', 'Unknown')}<br><br>"
                        f"<div style='font-size:0.8rem; border-left:3px solid #e5e7eb; padding-left:8px; margin-top:5px;'><i>{holding_txt}</i></div>"
                        f"</div>", unsafe_allow_html=True)
            
            # Fetch Missing vs Valid records via API endpoints
            try:
                full_res = requests.get(f"{API_URL}/cases/search", params={"query": target_node['case_name']}).json()
                miss_res = requests.get(f"{API_URL}/cases/{target_node['id']}/missing").json()
                mapped_cites = full_res.get("citations", [])
                unmapped = miss_res.get("missing_citations", [])
            except:
                mapped_cites = []
                unmapped = []
                
            if mapped_cites:
                st.markdown(f"<h4 style='font-size:0.9rem; font-weight:600;'>Mapped Citations in Graph</h4>", unsafe_allow_html=True)
                for c in mapped_cites:
                    st.markdown(f"<span style='color:#059669; font-size:0.85rem; font-weight:600;'>✓ {c}</span>", unsafe_allow_html=True)
            
            if unmapped:
                st.markdown(f"<h4 style='font-size:0.9rem; font-weight:600; margin-top:1rem;'>Missing Document Citations</h4>", unsafe_allow_html=True)
                for m in unmapped:
                    st.markdown(f"<span style='color:#dc2626; font-size:0.85rem; font-weight:600;'>✗ {m}</span>", unsafe_allow_html=True)
                
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Scrape PDF dynamically using Graph API filename pipeline
            target_filename = target_node.get('filename')
            if target_filename:
                pdf_path = os.path.join(DATA_DIR, "case_pdfs", target_filename)
                if os.path.exists(pdf_path):
                    if st.button("📄 View PDF Document", use_container_width=True):
                        try:
                            import os
                            os.startfile(pdf_path)
                            st.success(f"System launched {target_filename} natively.")
                        except Exception as e:
                            st.error(f"Error executing file block: {e}")
            
            if st.button("🗑️ Delete Node Entity", use_container_width=True):
                with st.spinner("Deleting specific node..."):
                    try:
                        requests.delete(f"{API_URL}/cases/{target_node['id']}")
                        log_event(f"[DB] Node DELETED via UI: {target_node.get('case_name')}")
                        st.success("Deleted!")
                        if "clicked_node" in st.query_params:
                            del st.query_params["clicked_node"]
                        st.rerun()
                    except Exception as e:
                        st.error("Deletion failed.")
                        log_event(f"[ERR] Deletion falied: {e}")
        else:
            # Display Circular KPI Progress Ring populated from backend metrics natively avoiding hardcodes
            try:
                stats = requests.get(f"{API_URL}/kg/stats").json()
                est = min(100, max(0, stats.get("saturation", 0)))
                present = stats.get("present_citations", 0)
                missing = stats.get("missing_citations", 0)
            except:
                est = 0
                present = 0
                missing = 0
                pass
            
            ring_html = f"""
            <div style="display:flex; justify-content:center; margin-top:3rem;">
                <div style="width:180px; height:180px; border-radius:50%; background:conic-gradient(#000000 {est}%, #e5e7eb 0); display:flex; align-items:center; justify-content:center; box-shadow: 0 4px 10px rgba(0,0,0,0.1);">
                    <div style="width:150px; height:150px; background:white; border-radius:50%; display:flex; flex-direction:column; align-items:center; justify-content:center;">
                        <span style="font-size:2.8rem; font-weight:800; color:#000000; line-height:1;">{est}%</span>
                        <span style="font-size:0.75rem; color:#6b7280; font-weight:700; text-transform:uppercase; letter-spacing:1px; margin-top:5px;">KG Saturation</span>
                    </div>
                </div>
            </div>
            <div style="text-align:center; margin-top:1.5rem;">
                <span style="color:#059669; font-weight:700;">{present} Detected Citations</span> <br> <span style="color:#dc2626; font-weight:700;">{missing} Missing Documents</span>
            </div>
            """
            st.markdown("<p style='text-align:center; font-weight:700; font-size:1.1rem; margin-top:20px; color:#111827;'>Global Evaluation Insights</p>", unsafe_allow_html=True)
            st.markdown(ring_html, unsafe_allow_html=True)
            
        st.markdown("<hr style='border-color:var(--border-color);'>", unsafe_allow_html=True)
        if st.button("🔄 Reload Document Index", type="primary", use_container_width=True):
            with st.spinner("Rebuilding Graph Matrix..."):
                try:
                    res = requests.post(f"{API_URL}/kg/rebuild")
                    log_event(f"[DB] Knowledge Graph fully rebuilt.")
                    if res.status_code == 200:
                        st.success(res.json()["message"])
                        if "clicked_node" in st.query_params:
                            del st.query_params["clicked_node"]
                        st.rerun()
                except Exception as e:
                    st.error(str(e))

    with c_graph:
        try:
            net = Network(height="650px", width="100%", bgcolor="white", font_color="#111827", directed=True, cdn_resources='remote')
            net.barnes_hut(gravity=-8000, central_gravity=0.4, spring_length=150, damping=0.09, overlap=0)
            
            options_json = """
            {
              "interaction": {
                "hover": true,
                "hoverConnectedEdges": true
              },
              "nodes": {
                "shape": "dot",
                "size": 18,
                "color": {
                  "background": "#000000",
                  "border": "#000000",
                  "highlight": {"background": "#374151", "border": "#ffffff"}
                },
                "font": {"color": "#111827", "size": 14, "face": "Inter", "weight": "600"},
                "borderWidth": 2
              },
              "edges": {
                "color": {"color": "#00f5ff", "highlight": "#ff00ff", "opacity": 0.9},
                "width": 2,
                "shadow": {
                  "enabled": true,
                  "color": "rgba(0, 245, 255, 0.8)",
                  "size": 10,
                  "x": 0,
                  "y": 0
                },
                "smooth": {"type": "continuous"}
              }
            }
            """
            net.set_options(options_json)
            
            valid_ids = {str(n["id"]) for n in all_cases}
            for n in all_cases:
                net.add_node(str(n["id"]), label=n["label"], title=n.get("title", n["label"]), color="#000000")
            for e in graph_data.get("edges", []):
                if str(e["source"]) in valid_ids and str(e["target"]) in valid_ids:
                    net.add_edge(str(e["source"]), str(e["target"]))
                
            with tempfile.NamedTemporaryFile(delete=False, suffix=".html", mode="w", encoding="utf-8") as tmp:
                net.save_graph(tmp.name)
                with open(tmp.name, "r", encoding="utf-8") as f:
                    html = f.read()
                
                # Re-inject Double Click Event Listener
                js_injection = """
                <script>
                network.on("doubleClick", function (params) {
                    if (params.nodes.length > 0) {
                        var nodeId = params.nodes[0];
                        window.parent.history.pushState(null, '', '?clicked_node=' + encodeURIComponent(nodeId));
                        var btns = window.parent.document.querySelectorAll('button');
                        for (var i=0; i<btns.length; i++) {
                            if (btns[i].innerText === 'HiddenGraphRefresh') {
                                btns[i].click();
                                break;
                            }
                        }
                    }
                });
                </script>
                """
                html = html.replace("</body>", js_injection + "</body>")
                components.html(html, height=670, scrolling=False)
                
        except Exception as e:
            st.error(f"Render failed: {e}")

# ─────────────────────────────────────────────────
# PAGE 4: Live System Logs
# ─────────────────────────────────────────────────
elif page == "📉 Live System Logs":
    st.markdown('<h3 style="color:var(--text-primary); font-weight:800; font-size:1.5rem;">Live System Terminal</h3>', unsafe_allow_html=True)
    st.caption("Active monitoring of data persistence, neuro-symbolic hallucinations, and system routes.")
    
    logs_str = "\n".join(st.session_state.system_logs)
    if not logs_str:
        logs_str = "No events logged in the current session."
        
    st.markdown(
        '<div class="audit-title-bar">'
        '<div class="audit-circle" style="background:#ef4444;"></div>'
        '<div class="audit-circle" style="background:#fbbf24;"></div>'
        '<div class="audit-circle" style="background:#22c55e;"></div>'
        '<span style="color:#d1d5db; font-size:0.8rem; margin-left:10px; font-weight:600; font-family:sans-serif;">calas-api-server — user@main</span>'
        '</div>',
        unsafe_allow_html=True
    )
    st.markdown(f'<div class="audit-log-box">{logs_str}</div>', unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🧹 Clear Logs", use_container_width=False):
        st.session_state.system_logs = ["[SYSTEM] INIT: CALAS Streamlit Console Online."]
        st.rerun()
