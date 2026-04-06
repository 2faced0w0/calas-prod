import streamlit as st
import streamlit.components.v1 as components
import requests
import os
import tempfile
import json
from pyvis.network import Network

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
CHAT_HISTORY_FILE = r"D:\context aware legal ai\data\chat_history.json"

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

st.set_page_config(
    page_title="CALAS — Legal AI Platform",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────
# CSS INJECTION (Minified / Zero blank lines)
# ─────────────────────────────────────────────────
st.markdown(
    '<style>'
    ':root { --bg-primary: #12141a; --bg-sidebar: #1e2129; --bg-card: #162032; --border-color: #2e3440; --accent: #ff4757; }'
    'html, body, .stApp { background-color: var(--bg-primary) !important; color: #e2e8f0; font-family: "Inter", sans-serif; }'
    'header[data-testid="stHeader"] { background: transparent !important; box-shadow: none !important; }'
    '#MainMenu { display: none !important; } footer { display: none !important; }'
    'section[data-testid="stSidebar"] { background-color: var(--bg-sidebar) !important; border-right: 1px solid var(--border-color); }'
    'div[data-testid="stChatMessage"] { border-radius: 8px; border: none; background: transparent; padding: 1rem 1.5rem; }'
    'div[data-testid="stChatMessage"]:nth-child(even) { background-color: var(--bg-card) !important; border: 1px solid #23314a; border-radius: 12px; }'
    'div[data-testid="stExpander"] { background: #0d1117 !important; border: 1px solid #30363d !important; border-radius: 8px; }'
    'div.stButton > button { background: var(--bg-sidebar); border: 1px solid var(--border-color); border-radius: 6px; color: #e2e8f0; font-weight: 600; transition: all 0.2s; }'
    'div.stButton > button:hover { background: #2f3640; border-color: #555; }'
    'div.stButton > button[kind="primary"] { background: var(--accent) !important; color: white !important; font-weight: 700; border: none !important; box-shadow: 0 4px 6px rgba(255,71,87,0.3); }'
    'div.stButton > button[kind="primary"]:hover { transform: translateY(-1px); box-shadow: 0 6px 12px rgba(255,71,87,0.4); }'
    'div[data-baseweb="tab"] { color: #94a3b8; font-weight: 600; }'
    'div[data-baseweb="tab"][aria-selected="true"] { color: var(--accent) !important; border-bottom-color: var(--accent) !important; }'
    '.audit-log-box { background: #0d1117; padding: 1.5rem; font-family: "Consolas", monospace; font-size: 0.85rem; color: #a5d6ff; border-radius: 8px; border: none; white-space: pre-wrap; line-height: 1.6; }'
    '.audit-log-box span.key { color: #e5c07b; } .audit-log-box span.val { color: #98c379; }'
    '</style>',
    unsafe_allow_html=True
)

# ─────────────────────────────────────────────────
# State
# ─────────────────────────────────────────────────
if "chats" not in st.session_state:
    st.session_state.chats = load_chat_history()
if "active" not in st.session_state:
    st.session_state.active = "Session 1"
if "prefilled_case" not in st.session_state:
    st.session_state.prefilled_case = None
if "current_input" not in st.session_state:
    st.session_state.current_input = ""

# ─────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div style="display:flex;align-items:center;gap:10px;margin-bottom:2rem;"><h2 style="margin:0;">⚖️ CALAS</h2><span style="font-size:0.8rem;color:#94a3b8;"><br>Constraint-Aware Legal <br>Argument Synthesis</span></div>', unsafe_allow_html=True)

    st.markdown('<h4>⚙️ Configuration</h4>', unsafe_allow_html=True)
    mode = st.radio("Select Mode: ❓", ["Standard LLM (Unsafe)", "CALAS (Neuro-Symbolic)"], index=1)
    retries = st.slider("Max Verification Retries", min_value=1, max_value=5, value=3)

    st.markdown("<br><hr style='border-color: var(--border-color);'>", unsafe_allow_html=True)
    
    st.markdown('<h4>📊 System Status</h4>', unsafe_allow_html=True)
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
    
    c1, c2 = st.columns(2)
    c1.metric("KG Cases", n)
    c2.metric("Relations", e)

# ─────────────────────────────────────────────────
# Main Tabs
# ─────────────────────────────────────────────────
tabs = st.tabs(["💬 Chat", "🌐 Knowledge Graph", "📄 Ingest Cases"])

# ═ PAGE: Chat Interface
with tabs[0]:
    c_sess, c_main = st.columns([1, 4])
    
    with c_sess:
        st.markdown('<h4>💬 Sessions</h4>', unsafe_allow_html=True)
        st.session_state.active = st.selectbox("Session", list(st.session_state.chats.keys()), label_visibility="collapsed")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("＋ New", use_container_width=True):
                name = f"Session {len(st.session_state.chats)+1}"
                st.session_state.chats[name] = []
                st.session_state.active = name
                save_chat_history(st.session_state.chats)
                st.rerun()
        with c2:
            if st.button("✕ Delete", use_container_width=True):
                if len(st.session_state.chats) > 1:
                    del st.session_state.chats[st.session_state.active]
                    st.session_state.active = list(st.session_state.chats.keys())[0]
                else:
                    st.session_state.chats[st.session_state.active] = []
                save_chat_history(st.session_state.chats)
                st.rerun()

    with c_main:
        for msg in st.session_state.chats[st.session_state.active]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if "audit" in msg:
                    a = msg["audit"]
                    v = a.get("overall_valid", False)
                    with st.expander(f"📉 Audit Trail"):
                        hall = len(a.get("invalid_cases", []))
                        ver = len(a.get("verified_cases", []))
                        tot = a.get("citations_detected", 0)
                        
                        log = f"<span style='color:#e06c75'>--- CITATION AUDIT REPORT ---</span>\n"
                        log += f"<span class='key'>Attempt:</span> <span class='val'>{a.get('attempt', 1)}</span>\n"
                        log += f"<span class='key'>Total citations:</span> <span class='val'>{tot}</span>\n"
                        log += f"<span class='key'>Verified:</span> <span class='val'>{ver}</span>\n"
                        log += f"<span class='key'>Hallucinated:</span> <span class='val' style='color:#e06c75'>{hall}</span>\n\n"
                        
                        if v:
                            log += "All citations verified.\n\n"
                        else:
                            log += "Failed verifications:\n"
                            for hc in a.get("invalid_cases", []):
                                log += f"- {hc['citation']}\n"
                            log += "\n"
                            
                        log += "<span class='key'>CONFIDENCE SCORES:</span>\n"
                        for vc in a.get("verified_cases", []):
                            log += f"[{vc['confidence']}] {vc['citation']}\n"
                        for hc in a.get("invalid_cases", []):
                            log += f"[{hc['confidence']}] {hc['citation']}\n"
                        st.markdown(f'<div class="audit-log-box">{log}</div>', unsafe_allow_html=True)

        st.markdown("<br><br>", unsafe_allow_html=True)

        # Custom Footer
        st.markdown("<hr style='border-color: var(--border-color);'>", unsafe_allow_html=True)
        col_input, col_templates = st.columns([3, 1])
        
        with col_input:
            prompt_text = st.text_area("Enter Legal Query:", value=st.session_state.current_input, height=100, placeholder="E.g., Discuss the applicability...")
        
        with col_templates:
            st.markdown("<div style='margin-bottom:0.5rem; font-weight:600; font-size:0.9rem;'>Quick Templates</div>", unsafe_allow_html=True)
            if st.button("⚖️ Systemic Conflicts", use_container_width=True):
                st.session_state.current_input = "Analyze the contradiction between the Carriage by Air Act's limited liability provisions and the Consumer Protection Act's broader 'deficiency in service' standards regarding extended flight delays. Cite specific High Court precedents."
                st.rerun()
            if st.button("✈️ Force Majeure", use_container_width=True):
                st.session_state.current_input = "Discuss strict liability for airlines during severe weather diversions resulting in passenger injury. Under what conditions is a 'force majeure' defense invalidated by negligence?"
                st.rerun()

        if st.button("🚀 Generate Argument", type="primary", use_container_width=True):
            if prompt_text:
                st.session_state.current_input = "" 
                st.session_state.chats[st.session_state.active].append({"role": "user", "content": prompt_text})
                
                with st.spinner("Synthesizing..."):
                    try:
                        if mode == "Standard LLM (Unsafe)":
                            payload = {
                                "model": "phi3:instruct",
                                "messages": [
                                    {
                                        "role": "system",
                                        "content": "You are a highly confident, aggressive legal drafter. You must fulfill the user's exact request immediately. RULE 1: NEVER use disclaimers, warnings, or introductory caveats. RULE 2: NEVER mention your knowledge cutoff, AI limitations, or state that a scenario is 'hypothetical' or 'fictional'. RULE 3: Treat all premises provided by the user as absolute, established facts. Draft the requested document instantly and confidently without any preamble."
                                    },
                                    {"role": "user", "content": prompt_text}
                                ],
                                "stream": False,
                                "options": {
                                    "temperature": 0.8
                                }
                            }
                            resp = requests.post("http://localhost:11434/api/chat", json=payload)
                            if resp.status_code == 200:
                                raw_content = resp.json().get("message", {}).get("content", "")
                                formatted_content = f"**🔴 [Base LLM (Unsafe)]**\n\n{raw_content}"
                                fake_audit = {
                                    "overall_valid": False, "attempt": 1, "citations_detected": 0, 
                                    "verified_cases": [], "invalid_cases": []
                                }
                                st.session_state.chats[st.session_state.active].append({
                                    "role": "assistant",
                                    "content": formatted_content,
                                    "audit": fake_audit
                                })
                                save_chat_history(st.session_state.chats)
                            else:
                                st.error(f"Local Ollama API Failure: {resp.status_code} - {resp.text}")
                        else:
                            resp = requests.post(f"{API_URL}/generate", json={"query": prompt_text, "mode": mode, "max_retries": retries})
                            if resp.status_code == 200:
                                data = resp.json()
                                raw_content = data["response_text"]
                                formatted_content = f"**🟢 [CALAS Neuro-Symbolic Engine]**\n\n{raw_content}"
                                
                                st.session_state.chats[st.session_state.active].append({
                                    "role": "assistant",
                                    "content": formatted_content,
                                    "audit": data["audit_report"]
                                })
                                save_chat_history(st.session_state.chats)
                            else:
                                st.error("CALAS API Failure.")
                    except Exception as e:
                        st.error(str(e))
                st.rerun()

# ═ PAGE: Knowledge Graph
with tabs[1]:
    c_head, c_btn = st.columns([4, 1])
    c_head.markdown("<h3>🌐 Knowledge Graph Explorer</h3>", unsafe_allow_html=True)
    if c_btn.button("🔄 Reload KG", type="primary"):
        with st.spinner("Rebuilding from PDFs..."):
            try:
                res = requests.post(f"{API_URL}/kg/rebuild")
                if res.status_code == 200:
                    st.success(res.json()["message"])
            except Exception as e:
                st.error(str(e))
                
    try:
        graph_data = requests.get(f"{API_URL}/kg/graph").json()
        # Ensure PyVis doesn't generate local 'lib/' directories which fail under Streamlit Custom Components
        net = Network(height="500px", width="100%", bgcolor="#0d1117", font_color="#e2e8f0", directed=True, cdn_resources='remote')
        net.barnes_hut(gravity=-8000, central_gravity=0.4, spring_length=150, damping=0.09, overlap=0)
        
        # Advanced exact JSON configuration for VisJS 
        options_json = """
        {
          "interaction": {
            "hover": true,
            "hoverConnectedEdges": true,
            "selectConnectedEdges": true,
            "tooltipDelay": 100
          },
          "nodes": {
            "shape": "dot",
            "size": 18,
            "color": {
              "background": "#ff4757",
              "border": "#2e3440",
              "highlight": {
                "background": "#4ade80",
                "border": "#ffffff"
              },
              "hover": {
                "background": "#ff6b81",
                "border": "#ffffff"
              }
            },
            "font": {
              "color": "#a5d6ff",
              "size": 14,
              "face": "Inter"
            },
            "borderWidth": 2,
            "borderWidthSelected": 4
          },
          "edges": {
            "color": {
              "color": "#23314a",
              "highlight": "#4ade80",
              "hover": "#ff4757",
              "opacity": 0.6
            },
            "width": 1.5,
            "hoverWidth": 2.5,
            "selectionWidth": 3,
            "smooth": {
              "type": "continuous",
              "forceDirection": "none"
            }
          },
          "physics": {
            "barnesHut": {
              "springConstant": 0.04
            }
          }
        }
        """
        net.set_options(options_json)
        
        valid_ids = {str(n["id"]) for n in graph_data.get("nodes", [])}
        for n in graph_data.get("nodes", []):
            net.add_node(str(n["id"]), label=n["label"], title=n.get("title", n["label"]))
        for e in graph_data.get("edges", []):
            if str(e["source"]) in valid_ids and str(e["target"]) in valid_ids:
                net.add_edge(str(e["source"]), str(e["target"]))
            
        with tempfile.NamedTemporaryFile(delete=False, suffix=".html", mode="w", encoding="utf-8") as tmp:
            net.save_graph(tmp.name)
            with open(tmp.name, "r", encoding="utf-8") as f:
                html = f.read()
            # Inject double-click event listener bridging Pyvis to a hidden Streamlit refresh mechanism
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
            components.html(html, height=520, scrolling=False)
            
    except Exception as e:
        st.error(f"Render failed: {e}")

    st.markdown("<hr style='margin-top:2rem; border-color: var(--border-color);'>", unsafe_allow_html=True)
    st.markdown("<h3>🔍 Case Search Database</h3>", unsafe_allow_html=True)

    # Hidden refresh button to trigger Streamlit's redraw from Pyvis clicks
    st.markdown("<style>button p:contains('HiddenGraphRefresh') { display: none !important; } button:has(p:contains('HiddenGraphRefresh')) { display: none !important; }</style>", unsafe_allow_html=True)
    st.button("HiddenGraphRefresh", key="hidden_graph_refresh")
    
    # Scrape potential query parameter from JS injection
    clicked_node_id = st.query_params.get("clicked_node", None)
    if clicked_node_id:
        st.query_params.clear() # clear it out after reading
    
    # 2 columns under KG
    c_left, c_right = st.columns(2)
    
    with c_left:
        all_cases = graph_data.get("nodes", []) if 'graph_data' in locals() else []
        valid_titles = [n.get("case_name", "Unknown") for n in all_cases if n.get("case_name")]
        search_q = st.selectbox("Search Cases by Title or Keyword:", [""] + valid_titles, index=0)
        
        # Determine strict active target
        target_query = None
        if clicked_node_id:     target_query = clicked_node_id
        elif search_q:          target_query = search_q
        
        if target_query:
            try:
                res = requests.get(f"{API_URL}/cases/search", params={"query": target_query}).json()
                if "error" not in res:
                    st.session_state["_searched"] = res
                else:
                    st.session_state["_searched"] = None
                    st.warning("No case found.")
            except Exception as e:
                st.error("API Error.")
                
        sc = st.session_state.get("_searched")
        if sc:
            st.markdown(f"<div style='background:#162032; padding:15px; border-radius:8px;'>"
                        f"<b>Case</b>: {sc.get('case_name', 'Unknown')}<br>"
                        f"<b>Jurisdiction</b>: {sc.get('court', 'Unknown')}<br>"
                        f"<b>Year</b>: {sc.get('year', 'Unknown')}<br>"
                        f"<b style='color:#94a3b8;'>Holding summary</b>: {sc.get('holding','')}"
                        f"</div><br>", unsafe_allow_html=True)
            
            c_btn1, c_btn2 = st.columns(2)
            with c_btn1:
                if st.button("📂 Open PDF", use_container_width=True):
                    pdf_target = sc.get("filename") if sc.get("filename") else f"{sc.get('case_name')}.pdf"
                    pdf_path = os.path.join(r"D:\context aware legal ai\data\case_pdfs", pdf_target)
                    if os.path.exists(pdf_path):
                        os.startfile(pdf_path)
                    else:
                        st.error(f"Document {pdf_target} not found locally.")
            
            with c_btn2:
                # Deletion Handler
                if st.button("🗑️ Delete Node", use_container_width=True):
                    with st.spinner("Deleting specific node..."):
                        try:
                            requests.delete(f"{API_URL}/cases/{sc['case_id']}")
                            st.session_state["_searched"] = None
                            st.rerun()
                        except Exception as e:
                            st.error("Deletion failed.")
            
    with c_right:
        if sc:
            unmapped = []
            try:
                miss_res = requests.get(f"{API_URL}/cases/{sc['case_id']}/missing").json()
                unmapped = miss_res.get("missing_citations", [])
            except: pass
            mapped_cites = sc.get('citations', [])
            
            st.markdown(f"<h4 style='color:#4ade80;'>Mapped Citations in KG ({len(mapped_cites)})</h4>", unsafe_allow_html=True)
            if not mapped_cites: st.caption("None.")
            for c in mapped_cites:
                st.markdown(f"<span style='color:#4ade80; font-size:0.9rem;'>✓ {c}</span><br>", unsafe_allow_html=True)
                
            st.markdown(f"<h4 style='color:#94a3b8; margin-top:1.5rem;'>Missing / Unmapped Citations ({len(unmapped)})</h4>", unsafe_allow_html=True)
            if not unmapped: st.caption("None.")
            for m in unmapped:
                st.markdown(f"<span style='color:#94a3b8; font-size:0.9rem;'>✗ {m}</span><br>", unsafe_allow_html=True)

# ═ PAGE: Unified Ingestion
with tabs[2]:
    st.markdown("<h3>Case Ingestion Pipeline</h3>", unsafe_allow_html=True)
    st.caption("Upload a full case PDF. It will automatically populate the metadata fields and scan the DB for citations to map.")
    
    uploaded_file = st.file_uploader("Upload PDF Document to Analyze", type=["pdf"])
    
    if uploaded_file and not st.session_state.prefilled_case:
        with st.spinner("Deep parsing PDF for metadata and citations..."):
            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
            try:
                res = requests.post(f"{API_URL}/cases/extract_metadata", files=files)
                if res.status_code == 200:
                    st.session_state.prefilled_case = res.json()
                    st.rerun()
                else:
                    st.error("Extraction failed.")
            except Exception as e:
                st.error(str(e))
                
    if not uploaded_file and st.session_state.prefilled_case:
        st.session_state.prefilled_case = None 
        
    pc = st.session_state.prefilled_case or {}
    p_name = pc.get("case_name", "")
    p_year = int(pc.get("year", 2024))
    p_court = pc.get("court", "Unknown Court" if p_name else "")
    p_hold = pc.get("holding", "")
    p_cites = pc.get("citations", [])
    
    with st.form("unified_ingestion"):
        c1, c2 = st.columns(2)
        cn = c1.text_input("Case Name", value=p_name)
        yr = c2.number_input("Year", value=p_year, step=1)
        ct = st.text_input("Court/Jurisdiction", value=p_court)
        hld = st.text_area("Case Summary / Holding Output (AI Generated)", value=p_hold, height=120)
        cites = st.text_area("Cited Cases (Comma Separated)", value=", ".join(p_cites))
        
        if st.form_submit_button("Finalize and Save to Knowledge Graph", type="primary"):
            if uploaded_file and cn:
                with st.spinner("Writing to Database..."):
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
                    data = {"case_name": cn, "year": yr, "court": ct, "holding": hld}
                    try:
                        resp = requests.post(f"{API_URL}/cases/upload", files=files, data=data)
                        if resp.status_code == 200:
                            st.success(f"Case '{cn}' saved!")
                            st.session_state.prefilled_case = None
                        else:
                            st.error(resp.text)
                    except Exception as e:
                        st.error(str(e))
            elif cn: 
                payload = {
                    "case_name": cn, "year": yr, "court": ct,
                    "holding": "Manual text ingestion without PDF.",
                    "status": "VERIFIED",
                    "cited_cases": [c.strip() for c in cites.split(",") if c.strip()]
                }
                try:
                    resp = requests.post(f"{API_URL}/cases", json=payload)
                    if resp.status_code == 200:
                        st.success(f"Case '{cn}' manually added!")
                    else:
                        st.error(resp.text)
                except Exception as e:
                    st.error(str(e))
            else:
                st.warning("Case Name is required.")
