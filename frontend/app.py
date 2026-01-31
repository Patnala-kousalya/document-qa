import streamlit as st
import requests
import time
import os
import json
from datetime import datetime
import uuid

# Page configuration
st.set_page_config(
    page_title="Document QA System",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Styling
st.markdown("""
<style>
    /* Premium Global Styling */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    
    .stApp {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        font-family: 'Inter', sans-serif;
    }
    
    /* Sidebar Overhaul */
    section[data-testid="stSidebar"] {
        background-color: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(10px);
        border-right: 1px solid rgba(0,0,0,0.05);
        box-shadow: 5px 0 15px rgba(0,0,0,0.02);
    }
    
    section[data-testid="stSidebar"] .stMarkdown h2 {
        color: #1a365d;
        font-weight: 800;
        letter-spacing: -0.5px;
        margin-bottom: 1.5rem;
    }

    /* Main Header */
    .main-header {
        font-family: 'Inter', sans-serif;
        font-weight: 800;
        font-size: 3.2rem;
        letter-spacing: -2px;
        background: linear-gradient(135deg, #1a365d 0%, #3182ce 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 2rem;
        text-align: left;
    }
    
    /* Professional Cards */
    .css-card {
        background: rgba(255, 255, 255, 0.8);
        padding: 2rem;
        border-radius: 20px;
        box-shadow: 0 10px 25px rgba(0,0,0,0.03);
        backdrop-filter: blur(5px);
        border: 1px solid rgba(255,255,255,0.3);
        margin-bottom: 1.5rem;
        transition: transform 0.2s ease;
    }
    
    .css-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 15px 35px rgba(0,0,0,0.05);
    }
    
    /* Section Titles */
    .section-header {
        font-size: 1.5rem;
        font-weight: 700;
        color: #2d3748;
        margin: 2rem 0 1rem 0;
        display: flex;
        align-items: center;
        border-left: 5px solid #3182ce;
        padding-left: 1rem;
    }
    
    /* Enhanced Chat Messages */
    .stChatMessage {
        border-radius: 15px !important;
        padding: 1rem !important;
        box-shadow: 0 2px 10px rgba(0,0,0,0.02);
    }
    
    /* Metadata and Badges */
    .message-metadata {
        font-size: 0.75rem;
        font-weight: 500;
        color: #718096;
        background: #edf2f7;
        padding: 2px 8px;
        border-radius: 12px;
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        margin-top: 0.8rem;
    }
    
    /* Source Blocks */
    .source-chunk {
        font-size: 0.9rem;
        padding: 1rem;
        background: #fff;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        border-left: 5px solid #3182ce;
        margin-top: 0.8rem;
    }
    
    /* Button Customization */
    .stButton>button {
        border-radius: 10px !important;
        font-weight: 600 !important;
        transition: all 0.2s !important;
    }
    
    .stButton>button:hover {
        border-color: #3182ce !important;
        color: #3182ce !important;
        box-shadow: 0 4px 12px rgba(49, 130, 206, 0.1) !important;
    }
</style>
""", unsafe_allow_html=True)

# Get API URL from environment
API_URL = os.getenv("API_URL", "http://localhost:8000")

# Initialize session state
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "documents" not in st.session_state:
    st.session_state.documents = {}
if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []
if "total_tokens" not in st.session_state:
    st.session_state.total_tokens = 0

# ==================== SIDEBAR ====================
with st.sidebar:
    st.markdown('<h2 style="color: #1f4788;">⚙️ Control Panel</h2>', unsafe_allow_html=True)
    
    # Session Management Card
    with st.container():
        st.markdown('<div class="css-card">', unsafe_allow_html=True)
        st.subheader("Session")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🆕 New", use_container_width=True):
                st.session_state.session_id = str(uuid.uuid4())
                st.session_state.conversation_history = []
                st.session_state.total_tokens = 0
                st.rerun()
        with col2:
            load_trigger = st.button("📂 Load", use_container_width=True)
        
        if load_trigger:
            session_id = st.text_input("Enter Session ID:")
            if session_id:
                try:
                    response = requests.get(f"{API_URL}/session/{session_id}")
                    if response.status_code == 200:
                        st.session_state.session_id = session_id
                        st.success("Loaded!")
                        st.rerun()
                except Exception as e:
                    st.error(f"Error: {str(e)}")
        
        if st.session_state.session_id:
            st.markdown(f"""
                <div style="background-color: #e7f3ff; padding: 0.5rem; border-radius: 5px; margin-top: 0.5rem;">
                    <code style="color: #0056b3;">ID: {st.session_state.session_id[:8]}...</code>
                </div>
            """, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # Document Management Card
    with st.container():
        st.markdown('<div class="css-card" style="margin-top: 1rem;">', unsafe_allow_html=True)
        st.subheader("Documents")
        uploaded_files = st.file_uploader(
            "Drop files here",
            type=["pdf", "docx", "txt"],
            accept_multiple_files=True,
            label_visibility="collapsed"
        )
        
        if uploaded_files:
            for uploaded_file in uploaded_files:
                if uploaded_file.name not in st.session_state.documents:
                    with st.spinner(f"Uploading {uploaded_file.name}..."):
                        try:
                            files = {"file": (uploaded_file.name, uploaded_file)}
                            response = requests.post(f"{API_URL}/upload", files=files)
                            
                            if response.status_code == 202:
                                doc_id = response.json()["document_id"]
                                st.session_state.documents[uploaded_file.name] = {
                                    "id": doc_id,
                                    "status": "processing"
                                }
                                st.rerun()
                        except Exception as e:
                            st.error(f"Error: {str(e)}")

        # Status Polling & Display
        if st.session_state.documents:
            st.markdown("---")
            for filename, info in list(st.session_state.documents.items()):
                doc_id = info["id"]
                status = info["status"]
                
                if status == "processing":
                    try:
                        status_response = requests.get(f"{API_URL}/documents/{doc_id}/status")
                        if status_response.status_code == 200:
                            new_status = status_response.json()["status"]
                            st.session_state.documents[filename]["status"] = new_status
                            if new_status == "completed":
                                st.rerun()
                    except:
                        pass
                
                icon = "⏳" if status == "processing" else "✅" if status == "completed" else "❌"
                st.markdown(f"""
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.3rem;">
                        <span style="font-size: 0.9rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 150px;">{icon} {filename}</span>
                        <span style="font-size: 0.7rem; color: #666;">{status}</span>
                    </div>
                """, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ==================== MAIN CONTENT ====================

st.markdown('<h1 class="main-header">Insights AI</h1>', unsafe_allow_html=True)

# Check if session exists
if not st.session_state.session_id:
    st.markdown("""
        <div class="css-card">
            <h2 style="color: #1a365d; margin-top: 0;">Elevate Your Document Intelligence</h2>
            <p style="color: #4a5568; font-size: 1.1rem; line-height: 1.6;">
                Transform static documents into interactive knowledge assets. Insights AI uses advanced neural models 
                to parse, index, and query your data with precision.
            </p>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; margin-top: 2rem;">
                <div style="background: white; padding: 1.5rem; border-radius: 15px; border: 1px solid #e2e8f0;">
                    <h4 style="margin: 0 0 0.5rem 0; color: #2b6cb0;">🚀 Quick Start</h4>
                    <p style="margin: 0; font-size: 0.9rem; color: #718096;">Initialize a new session and upload your research papers, reports, or legal texts.</p>
                </div>
                <div style="background: white; padding: 1.5rem; border-radius: 15px; border: 1px solid #e2e8f0;">
                    <h4 style="margin: 0 0 0.5rem 0; color: #2b6cb0;">🔍 Deep Search</h4>
                    <p style="margin: 0; font-size: 0.9rem; color: #718096;">Ask complex questions and receive cited answers grounded in your specific documents.</p>
                </div>
            </div>
            <p style="margin-top: 2rem; color: #a0aec0; font-size: 0.85rem;">
                ← Use the control panel to begin your analysis.
            </p>
        </div>
    """, unsafe_allow_html=True)
else:
    # Tabs for different views with custom styling
    tab1, tab2, tab3 = st.tabs(["💬 Intelligence Chat", "📊 Document Analytics", "📥 Export Hub"])
    
    # ==================== Q&A TAB ====================
    with tab1:
        # Display conversation history using native chat UI
        for msg in st.session_state.conversation_history:
            with st.chat_message(msg["role"], avatar="🤖" if msg["role"] == "assistant" else "🧑"):
                st.markdown(msg["content"])
                if msg["role"] == "assistant":
                    st.markdown(f"""
                        <div class="message-metadata">
                            <span>⚡ {msg.get('tokens', 0)} tokens processed</span>
                            <span>•</span>
                            <span>📦 Batch efficiency: {msg.get('batch_size', 0)}x</span>
                        </div>
                    """, unsafe_allow_html=True)
                    
                    if "sources" in msg and msg["sources"]:
                        with st.expander("📝 Verified References"):
                            for src in msg["sources"]:
                                st.markdown(f"""
                                    <div class="source-chunk">
                                        <div style="font-weight: 600; color: #3182ce; margin-bottom: 5px; font-size: 0.8rem;">
                                            DOC: {src['document_id'][:12]}... • SECTOR {src['chunk_id']}
                                        </div>
                                        <div style="color: #4a5568; line-height: 1.4 italic;">
                                            "{src['text'][:300]}..."
                                        </div>
                                    </div>
                                """, unsafe_allow_html=True)

        # Chat input
        if not any(doc["status"] == "completed" for doc in st.session_state.documents.values()):
            st.info("Waiting for documents to be processed...")
        else:
            if prompt := st.chat_input("Ask a question about your documents..."):
                # Add user message to history
                st.session_state.conversation_history.append({
                    "role": "user",
                    "content": prompt,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Display user message immediately
                with st.chat_message("user", avatar="🧑"):
                    st.markdown(prompt)
                
                # Generate assistant response
                with st.chat_message("assistant", avatar="🤖"):
                    with st.spinner("Thinking..."):
                        try:
                            doc_ids = [d["id"] for d in st.session_state.documents.values() if d["status"] == "completed"]
                            response = requests.post(
                                f"{API_URL}/ask",
                                json={
                                    "session_id": st.session_state.session_id,
                                    "document_ids": doc_ids,
                                    "question": prompt
                                }
                            )
                            
                            if response.status_code == 200:
                                result = response.json()
                                answer = result["answer"]
                                tokens = result["tokens_used"]["total_tokens"]
                                batch = result["batch_size"]
                                sources = result.get("source_chunks", [])
                                
                                st.markdown(answer)
                                st.markdown(f"""
                                    <div class="message-metadata">
                                        <span>🔢 {tokens} tokens</span>
                                        <span>📦 Batch size: {batch}</span>
                                    </div>
                                """, unsafe_allow_html=True)
                                
                                # Store in history
                                st.session_state.conversation_history.append({
                                    "role": "assistant",
                                    "content": answer,
                                    "timestamp": datetime.now().isoformat(),
                                    "tokens": tokens,
                                    "batch_size": batch,
                                    "sources": sources
                                })
                                st.session_state.total_tokens += tokens
                                st.rerun()
                            else:
                                st.error(f"Error: {response.text}")
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
    
    # ==================== ANALYTICS TAB ====================
    with tab2:
        st.markdown('<div class="css-card">', unsafe_allow_html=True)
        st.markdown('<h3 style="color: #1a365d; margin-top: 0;">📈 Performance Metrics</h3>', unsafe_allow_html=True)
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Tokens", f"{st.session_state.total_tokens:,}")
        with col2:
            st.metric("Conversation Depth", len(st.session_state.conversation_history))
        with col3:
            st.metric("Active Assets", len(st.session_state.documents))
        st.markdown('</div>', unsafe_allow_html=True)
        
        if st.session_state.documents:
            st.markdown('<h3 class="section-header">📄 Asset Inventory</h3>', unsafe_allow_html=True)
            for name, info in st.session_state.documents.items():
                with st.expander(f"📁 {name}"):
                    st.markdown(f"""
                        <div style="background: #f7fafc; padding: 1rem; border-radius: 10px;">
                            <p style="margin: 0; font-size: 0.9rem;"><strong>UUID:</strong> <code>{info['id']}</code></p>
                            <p style="margin: 0; font-size: 0.9rem;"><strong>Status:</strong> <span style="color: #38a169; font-weight: 600;">{info['status'].upper()}</span></p>
                        </div>
                    """, unsafe_allow_html=True)
                    if info["status"] == "completed":
                        if st.button("Inspect Data Sectors", key=f"btn_{info['id']}"):
                            res = requests.get(f"{API_URL}/documents/{info['id']}/chunks")
                            if res.status_code == 200:
                                for chunk in res.json()["chunks"][:5]:
                                    st.markdown(f"""
                                        <div style="padding: 10px; border-bottom: 1px solid #edf2f7; font-size: 0.85rem; color: #718096;">
                                            {chunk['text'][:200]}...
                                        </div>
                                    """, unsafe_allow_html=True)
    
    # ==================== EXPORT TAB ====================
    with tab3:
        st.markdown('<div class="css-card" style="text-align: center; padding: 3rem;">', unsafe_allow_html=True)
        st.markdown('<h2 style="color: #1a365d;">📥 Knowledge Export</h2>', unsafe_allow_html=True)
        if st.session_state.conversation_history:
            st.markdown("""
                <p style="color: #4a5568; margin-bottom: 2rem;">
                    Compile your research and dialogue into a high-fidelity PDF report.<br/>
                    Perfect for archiving or sharing with stakeholders.
                </p>
            """, unsafe_allow_html=True)
            if st.button("🎯 Compile Professional Report", use_container_width=True):
                try:
                    with st.spinner("Synthesizing Report..."):
                        response = requests.get(f"{API_URL}/session/{st.session_state.session_id}/export")
                        if response.status_code == 200:
                            st.download_button(
                                label="⬇️ Download Intelligence Report",
                                data=response.content,
                                file_name=f"Insights_Report_{st.session_state.session_id[:8]}.pdf",
                                mime="application/pdf",
                                use_container_width=True
                            )
                except Exception as e:
                    st.error(f"Synthesis failed: {str(e)}")
        else:
            st.warning("No active dialogue found. Please initiate a query to enable report generation.")
        st.markdown('</div>', unsafe_allow_html=True)

# ==================== FOOTER ====================
st.divider()
st.caption("Document QA System v1.0 | Powered by Google Gemini API")
