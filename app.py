import streamlit as st
from config import settings as S
from core import store, rag
from modules import knowledge_gap_detector as gap, what_if_simulator as sim, knowledge_mapper as km, image_generator as img
from database import history_manager as hist

st.set_page_config(page_title="IntelliTransform AI", page_icon="✦", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:#f5f7fb;color:#172033;}
.block-container {max-width:1280px;padding-top:2rem;padding-bottom:3rem;}
[data-testid="stSidebar"] {background:#101a2b;}
[data-testid="stSidebar"] * {color:#eef3fb;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color:#aab8cc;}
h1,h2,h3 {font-family:'Manrope',sans-serif;letter-spacing:-.035em;color:#172033;}
.hero {background:linear-gradient(115deg,#14243d,#263e64);padding:30px 34px;border-radius:20px;color:white;margin:4px 0 24px 0;}
.hero h1 {color:white;font-size:2rem;margin:0 0 8px 0;}
.hero p {color:#d3deed;margin:0;font-size:1rem;}
.section-kicker {color:#526782;text-transform:uppercase;letter-spacing:.13em;font-size:.72rem;font-weight:700;margin-bottom:5px;}
.panel {background:white;border:1px solid #e6ebf2;border-radius:16px;padding:20px 22px;margin:10px 0;}
.metric-label {color:#63738a;font-size:.85rem;}
div[data-testid="stMetric"] {background:white;border:1px solid #e6ebf2;padding:16px;border-radius:14px;}
.stButton>button {border-radius:10px;font-weight:650;min-height:2.7rem;}
.stButton>button[kind="primary"] {background:#2458a6;border-color:#2458a6;}
[data-testid="stFileUploader"] {background:white;border:1px dashed #a9b9ce;border-radius:14px;padding:12px;}
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=20, show_spinner=False)
def cached_models():
    return store.models()

@st.cache_data(ttl=15, show_spinner=False)
def cached_chunks():
    return store.all_chunks()

def refresh_data():
    cached_chunks.clear()
    cached_models.clear()

models = cached_models()
llms = [m for m in models if "embed" not in m.lower()]
default_model = S.LLM if S.LLM in llms else ("llama3.2:1b" if "llama3.2:1b" in llms else (llms[0] if llms else S.LLM))
if "selected_model" not in st.session_state:
    st.session_state.selected_model = default_model

nav_options = ["Overview", "Document Library", "Ask Intelligence", "What-if Simulator", "Knowledge Gaps", "Knowledge Map", "Visual Studio", "Activity"]
if st.session_state.get("nav_target") in nav_options:
    st.session_state["nav_choice"] = st.session_state.pop("nav_target")
with st.sidebar:
    st.markdown("## ✦ IntelliTransform")
    st.caption("DOCUMENT INTELLIGENCE PLATFORM")
    st.divider()
    page = st.radio("WORKSPACE", nav_options, key="nav_choice", label_visibility="visible")
    st.divider()
    if llms:
        st.session_state.selected_model = st.selectbox("AI reasoning profile", llms, index=llms.index(st.session_state.selected_model) if st.session_state.selected_model in llms else 0)
    else:
        st.warning("AI service is not connected. Start Ollama before using AI features.")
    st.caption("Private workspace · Local document processing")

model = st.session_state.selected_model
chunks = cached_chunks()
sources = sorted({c.get("source","Document") for c in chunks})

def hero(title, subtitle, eyebrow="INTELLIGENCE WORKSPACE"):
    st.markdown(f'<div class="hero"><div style="font-size:.72rem;letter-spacing:.15em;color:#9db7da;font-weight:700;margin-bottom:9px">{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

def require_docs():
    if not chunks:
        st.info("Your document library is empty. Add a PDF, TXT or Markdown file to begin.")
        return False
    return True

if page == "Overview":
    hero("Turn documents into confident decisions.", "A connected workspace to understand information, explore alternatives and identify what matters next.")
    a,b,c = st.columns(3)
    a.metric("Documents in workspace", len(sources))
    b.metric("Knowledge segments", len(chunks))
    c.metric("Workspace activity", len(hist.recent(100)))
    st.markdown("### Your decision workflow")
    cards = st.columns(3)
    for col, num, title, desc in [
        (cards[0],"01","Bring in knowledge","Upload reports, policies, research and business documents."),
        (cards[1],"02","Explore intelligence","Ask grounded questions, map concepts and find knowledge gaps."),
        (cards[2],"03","Evaluate what-if outcomes","Compare alternative decisions, benefits, risks and trade-offs.")
    ]:
        with col:
            st.markdown(f'<div class="panel"><div style="color:#2d65b4;font-weight:800;font-size:1.5rem">{num}</div><h3 style="font-size:1.1rem">{title}</h3><p style="color:#62738a">{desc}</p></div>',unsafe_allow_html=True)
    st.markdown("### Continue your work")
    x,y = st.columns(2)
    with x:
        if st.button("＋ Add documents", use_container_width=True):
            st.session_state["nav_target"]="Document Library"; st.rerun()
    with y:
        if st.button("Explore What-if Simulator", type="primary", use_container_width=True):
            st.session_state["nav_target"]="What-if Simulator"; st.rerun()

elif page == "Document Library":
    hero("Document Library", "Build a trusted knowledge base from the files that inform your decisions.", "KNOWLEDGE MANAGEMENT")
    uploaded = st.file_uploader("Add documents", type=["pdf","txt","md"], accept_multiple_files=True, help="PDF, TXT and Markdown files are supported.")
    pasted = st.text_area("Or add a note", placeholder="Paste policy, scenario, research findings or other context here…", height=120)
    note_name = st.text_input("Note title", "workspace_note.txt")
    if st.button("Process documents", type="primary", disabled=not (uploaded or pasted.strip())):
        items = [(f.name,f.getvalue()) for f in (uploaded or [])]
        if pasted.strip(): items.append((note_name if note_name.endswith(".txt") else note_name+".txt",pasted.encode("utf-8")))
        for name,data in items:
            try:
                with st.spinner(f"Processing {name}…"):
                    result=store.ingest(name,data)
                hist.log("document",f"{name}: {result}")
                st.success(f"{name} — {result}")
            except Exception as e: st.error(f"{name}: {e}")
        refresh_data()
        st.rerun()
    st.markdown("### Available documents")
    if sources:
        for source in sources:
            items=[c for c in chunks if c.get("source")==source]
            st.markdown(f'<div class="panel"><b>▤ &nbsp;{source}</b><div style="color:#6b7b91;font-size:.86rem;margin-top:5px">{len(items)} knowledge segments indexed</div></div>',unsafe_allow_html=True)
    else: st.info("No documents have been added yet.")

elif page == "Ask Intelligence":
    hero("Ask Intelligence", "Get answers grounded in your documents, with traceable supporting passages.", "DOCUMENT Q&A")
    if require_docs():
        q=st.text_area("What would you like to understand?",placeholder="Ask a question about your uploaded documents…",height=90)
        if st.button("Generate answer",type="primary",disabled=not q.strip()):
            try:
                with st.spinner("Searching evidence and preparing an answer…"):
                    result=rag.answer(q,model)
                st.markdown("### Answer")
                st.markdown(result["answer"])
                st.caption(f"Evidence coverage: {result['coverage']:.0%} · Retrieval similarity: {result['similarity']:.2f}")
                if not result["sufficient"]: st.warning("The available documents may not contain enough evidence for a reliable answer.")
                if result["hits"]:
                    st.markdown("### Supporting evidence")
                    for i,item in enumerate(result["hits"],1):
                        with st.expander(f"Source {i} · {rag.cite(item)}"): st.write(item["text"])
                hist.log("question",q)
            except Exception as e: st.error(f"Could not complete the request: {e}")

elif page == "What-if Simulator":
    hero("What-if Simulator", "Explore alternative futures before making a decision. The AI identifies the scenario, proposes changes and evaluates benefits, risks and trade-offs.", "DECISION INTELLIGENCE")
    if True:
        st.markdown("### Define the decision context")
        st.caption("The simulator works across domains — business, finance, operations, education, technology, policy, research and more.")
        if not chunks:
            st.info("No documents are indexed yet. You can still enter a scenario directly below, or add documents in Document Library.")
        default_context = st.session_state.get("scenario_context","")
        scenario_text=st.text_area("Scenario or decision to evaluate (optional)",value=default_context,placeholder="Example: Our organisation plans to move all customer support to an AI-assisted model next quarter. Evaluate alternative approaches.",height=130)
        objective=st.selectbox("Decision priority",["Balanced outcome","Maximise benefits","Minimise risks","Reduce cost","Improve speed or efficiency","Improve quality or user experience"])
        if st.button("Analyse alternative scenarios",type="primary",use_container_width=True):
            try:
                with st.spinner("Reading your documents, generating alternatives and evaluating outcomes…"):
                    report=sim.analyse(chunks,model,scenario_text,objective)
                st.session_state["whatif_report"]=report
                st.session_state["scenario_context"]=scenario_text
                hist.log("what-if", (scenario_text or "Document-derived scenario")[:500])
            except Exception as e:
                st.error(f"Scenario analysis could not be completed: {e}")
                st.info("Check that Ollama is running and the selected model is available. No source documents have been changed.")
        report=st.session_state.get("whatif_report")
        if report:
            st.divider()
            st.markdown("### Decision brief")
            st.markdown(report.get("context",""))
            st.markdown("### Alternative scenarios")
            for i,s in enumerate(report.get("alternatives",[]),1):
                with st.container(border=True):
                    st.markdown(f"#### {i}. {s.get('name','Alternative scenario')}")
                    st.markdown(s.get("change",""))
                    left,right=st.columns(2)
                    with left:
                        st.markdown("**Potential benefits**")
                        for v in s.get("benefits",[]): st.markdown(f"- {v}")
                    with right:
                        st.markdown("**Risks and trade-offs**")
                        for v in s.get("risks",[]): st.markdown(f"- {v}")
                    st.markdown(f"**Expected outcome:** {s.get('outcome','Not specified')}")
                    st.caption(f"Feasibility: {s.get('feasibility','Not assessed')} · Confidence: {s.get('confidence','Qualitative estimate')}")
            st.markdown("### Comparative recommendation")
            st.markdown(report.get("recommendation",""))
            st.warning("These are AI-generated scenario explorations based on the available documents, not guaranteed forecasts. Validate assumptions and evidence before acting.")
            st.download_button("Download decision brief",sim.to_markdown(report),"what_if_decision_brief.md")
        else:
            st.markdown('<div class="panel"><b>How the analysis works</b><p style="color:#62738a">1. Understand the source context → 2. Identify decision variables → 3. Generate distinct alternatives → 4. Assess benefits and risks → 5. Compare outcomes and recommend a path.</p></div>',unsafe_allow_html=True)

elif page == "Knowledge Gaps":
    hero("Knowledge Gaps", "Discover missing, incomplete and well-covered topics in your document set.", "COVERAGE ANALYSIS")
    if require_docs():
        src=st.selectbox("Choose a document to review",sources)
        if st.button("Summarise document",type="primary"):
            try:
                with st.spinner("Analysing document topics…"): st.write(gap.analyse([c for c in chunks if c["source"]==src],model))
            except Exception as e: st.error(str(e))
        reference=st.text_area("Reference topics or requirements",placeholder="Enter one topic per line to compare against your documents…")
        if st.button("Identify knowledge gaps",disabled=not reference.strip()):
            try:
                with st.spinner("Comparing topics with document evidence…"):
                    rows=gap.compare(reference)
                st.dataframe(rows,use_container_width=True,hide_index=True)
                st.download_button("Download gap report","\n".join(" | ".join(str(v) for v in r.values()) for r in rows),"knowledge_gaps.txt")
                hist.log("gap analysis",f"{len(rows)} topics")
            except Exception as e: st.error(str(e))
        topic=st.text_input("Check a topic for possible contradictions")
        if st.button("Check contradictions",disabled=not topic.strip()):
            try:
                with st.spinner("Comparing retrieved passages…"): st.write(gap.contradictions(topic,model))
            except Exception as e: st.error(str(e))

elif page == "Knowledge Map":
    hero("Knowledge Map", "See the concepts that connect your documents and identify weakly connected themes.", "CONCEPT EXPLORATION")
    if require_docs():
        dot,weak=km.build(chunks)
        st.graphviz_chart(dot,use_container_width=True)
        st.markdown("**Weakly connected concepts**")
        st.write(", ".join(weak) if weak else "No weakly connected concepts detected.")
        st.caption("Connections indicate terms that occur within the same document segment; they are exploratory links, not verified causal relationships.")

elif page == "Visual Studio":
    hero("Visual Studio", "Create a visual concept from your decision context and supporting document evidence.", "GENERATIVE VISUALS")
    topic=st.text_area("Visual concept",placeholder="Describe the concept, process or idea to visualise…",height=100)
    style=st.selectbox("Visual direction",img.STYLES)
    if st.button("Generate visual",type="primary",disabled=not topic.strip()):
        try:
            hits=store.search(topic,2) if chunks else []
            prompt=f"{style} style visual about: {topic}. Context: "+" ".join(c["text"][:300] for c in hits)
            with st.spinner("Creating visual…"):
                data,mime=img.generate_image(prompt)
            st.image(data,use_container_width=True)
            st.download_button("Download visual",data,"intellitransform_visual."+mime.split("/")[-1],mime)
            hist.log("image",topic)
        except Exception as e: st.error(f"Visual generation failed: {e}. Check image service configuration.")

elif page == "Activity":
    hero("Activity", "A record of document processing and analysis performed in this workspace.", "WORKSPACE HISTORY")
    rows=hist.recent()
    if rows: st.dataframe(rows,use_container_width=True,hide_index=True)
    else: st.info("No activity has been recorded yet.")
