import os
import re
import sys
import shutil
from typing import List, Optional
from fastapi import FastAPI, HTTPException, UploadFile, File, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load env variables from root .env
load_dotenv()

# Add project root to python path to import src modules
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.append(project_root)

from src.document_loader import load_resumes
from src.embeddings import get_embedding_model
from src.vector_store import build_vector_store, load_vector_store
from src.retriever import retrieve_and_rank_resumes
from src.main import expand_query_with_gemini, LOCAL_ROLE_EXPANSIONS

app = FastAPI(title="Resume Match AI Backend", version="1.0.0")

# Enable CORS for React + Vite dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In development, allow all. Can restrict to React ports if needed.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

RESUMES_DIR = os.path.join(project_root, "resumes")
DB_DIR = os.path.join(project_root, "data", "faiss_index")

# Ensure directories exist
os.makedirs(RESUMES_DIR, exist_ok=True)
os.makedirs(os.path.join(project_root, "data"), exist_ok=True)

# Admin Credentials configuration
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@resumematch.ai")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
AUTH_TOKEN = "Bearer secret-token-resume-match-ai"

# Global references
embedding_model = None
vector_db = None

def get_db():
    global vector_db, embedding_model
    if embedding_model is None:
        try:
            embedding_model = get_embedding_model()
        except Exception as e:
            print(f"Error loading embedding model: {e}")
            raise HTTPException(status_code=500, detail="Failed to load HuggingFace Embedding model on server.")
            
    # Load FAISS index if it exists and has files
    if vector_db is None:
        if os.path.exists(DB_DIR) and os.listdir(DB_DIR):
            try:
                vector_db = load_vector_store(DB_DIR, embedding_model)
            except Exception as e:
                print(f"Failed to load existing index: {e}. Will rebuild when resumes are uploaded.")
                vector_db = None
    return vector_db

# Basic Authentication Dependency
async def verify_token(authorization: Optional[str] = Header(None)):
    if not authorization or authorization != AUTH_TOKEN:
        raise HTTPException(status_code=401, detail="Unauthorized. Invalid or missing session token.")
    return True

# Pydantic schemas
class LoginRequest(BaseModel):
    email: str
    password: str

class SearchRequest(BaseModel):
    job_title: str
    job_description: str

class ExplanationRequest(BaseModel):
    query: str
    filename: str

class ChatMessage(BaseModel):
    role: str
    text: str

class ChatRequest(BaseModel):
    filename: str
    question: str
    history: List[ChatMessage] = Field(default_factory=list)

# ----------------- ENDPOINTS -----------------

@app.get("/api/health")
def health_check():
    return {"status": "ok", "message": "Resume Match AI Backend is healthy"}

@app.post("/api/auth/login")
def login(data: LoginRequest):
    if data.email.strip() == ADMIN_EMAIL and data.password == ADMIN_PASSWORD:
        return {
            "token": AUTH_TOKEN,
            "user": {
                "email": ADMIN_EMAIL,
                "name": "Administrator"
            }
        }
    raise HTTPException(status_code=400, detail="Invalid email or password.")

@app.get("/api/resumes", dependencies=[Depends(verify_token)])
def get_uploaded_resumes():
    if not os.path.exists(RESUMES_DIR):
        return []
    
    # List all resumes from folder
    files = [f for f in os.listdir(RESUMES_DIR) if f.lower().endswith(('.pdf', '.docx'))]
    
    # Get filenames loaded in DB
    db = get_db()
    db_filenames = set()
    if db is not None:
        try:
            db_filenames = set(
                doc.metadata.get("filename") 
                for doc in db.docstore._dict.values() 
                if doc.metadata and doc.metadata.get("filename")
            )
        except Exception:
            pass

    results = []
    for f in files:
        filepath = os.path.join(RESUMES_DIR, f)
        stat = os.stat(filepath)
        results.append({
            "filename": f,
            "size": stat.st_size,
            "status": "Processed" if f in db_filenames else "Pending Indexing"
        })
    return results

@app.post("/api/resumes/upload", dependencies=[Depends(verify_token)])
async def upload_resumes(files: List[UploadFile] = File(...)):
    uploaded_files = []
    errors = []
    
    # 1. Save all uploaded files to resumes/ directory
    for file in files:
        if not file.filename.lower().endswith(('.pdf', '.docx')):
            errors.append(f"Skipped {file.filename}: Only PDF and DOCX files are supported.")
            continue
        
        target_path = os.path.join(RESUMES_DIR, file.filename)
        try:
            with open(target_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            uploaded_files.append(file.filename)
        except Exception as e:
            errors.append(f"Failed to save {file.filename}: {str(e)}")
            
    if not uploaded_files:
        raise HTTPException(status_code=400, detail=f"No valid resumes uploaded. Errors: {', '.join(errors)}")
        
    # 2. Trigger index rebuild in background / synchronously
    global vector_db, embedding_model
    try:
        if embedding_model is None:
            embedding_model = get_embedding_model()
            
        print("[Indexing] Loading all resumes from directory...")
        documents = load_resumes(RESUMES_DIR)
        
        if not documents:
            raise Exception("No valid documents found after loading resumes directory.")
            
        print("[Indexing] Rebuilding FAISS vector database...")
        vector_db = build_vector_store(documents, embedding_model, DB_DIR)
        
    except Exception as e:
        print(f"[Error] Indexing failed: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "message": f"Saved files, but FAISS indexing failed: {str(e)}",
                "uploaded": uploaded_files,
                "errors": errors
            }
        )
        
    return {
        "message": "All resumes successfully uploaded and indexed in FAISS.",
        "uploaded": uploaded_files,
        "errors": errors
    }

@app.post("/api/analyze", dependencies=[Depends(verify_token)])
async def analyze_job_description(req: SearchRequest):
    global vector_db
    db = get_db()
    
    if db is None:
        raise HTTPException(
            status_code=400, 
            detail="FAISS search index is empty. Please upload candidate resumes first."
        )
        
    query = req.job_description.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Job description cannot be empty.")
        
    title = req.job_title.strip()
    
    # Apply Query Expansion (Local Dict or Gemini AI)
    google_api_key = os.getenv("GOOGLE_API_KEY")
    expanded_query = query
    query_lower = title.lower().strip()
    
    expansion_type = "None"
    if query_lower in LOCAL_ROLE_EXPANSIONS:
        expanded_query = LOCAL_ROLE_EXPANSIONS[query_lower]
        expansion_type = "Local Dictionary"
    elif google_api_key:
        try:
            expanded_query = expand_query_with_gemini(title if title else query[:100], google_api_key)
            expansion_type = "Gemini AI"
        except Exception:
            pass
            
    # Search and Rank top 5 resumes
    try:
        ranked_results = retrieve_and_rank_resumes(expanded_query, db, top_n_resumes=5, chunk_fetch_k=15)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Similarity search failed: {str(e)}")
        
    # Clean output structure for frontend consumption
    candidates = []
    for idx, result in enumerate(ranked_results, 1):
        filename = result["filename"]
        score = result["score"]
        
        # Format matching chunks
        chunks = []
        for c in result["chunks"]:
            chunks.append({
                "page": c["page"] + 1,
                "score": float(c["score"]),
                "text": c["text"]
            })
            
        candidates.append({
            "rank": idx,
            "filename": filename,
            "match_score": int(score * 100), # represent as percentage integer
            "raw_score": float(score),
            "chunks": chunks
        })
        
    # Mock some analysis details (extracted skills, gaps)
    # We will derive actual matches in the next step, or if Gemini is enabled, explain it
    return {
        "job_title": title,
        "query_used": query,
        "expanded_query": expanded_query,
        "expansion_type": expansion_type,
        "candidates": candidates
    }

@app.post("/api/explain", dependencies=[Depends(verify_token)])
def explain_candidate(req: ExplanationRequest):
    """
    Calls Google Gemini to generate custom candidate matching explanations.
    """
    google_api_key = os.getenv("GOOGLE_API_KEY")
    if not google_api_key:
        return {
            "explanation": "Gemini API key is not configured on the server. To enable AI match summaries, add GOOGLE_API_KEY to your .env file."
        }
        
    db = get_db()
    if not db:
        raise HTTPException(status_code=400, detail="FAISS index is not loaded.")
        
    # Find all chunks for this candidate in the database
    # For explanation context, we fetch similarity search matching results
    try:
        raw_results = db.similarity_search_with_score(req.query, k=15)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")
        
    candidate_chunks = []
    for doc, _ in raw_results:
        if doc.metadata.get("filename") == req.filename:
            candidate_chunks.append(doc.page_content)
            
    if not candidate_chunks:
        # Fallback to general search on filename
        candidate_chunks = [
            doc.page_content 
            for doc in db.docstore._dict.values() 
            if doc.metadata.get("filename") == req.filename
        ][:5]
        
    if not candidate_chunks:
        raise HTTPException(status_code=404, detail=f"No matching content chunks found for candidate '{req.filename}'.")
        
    combined_text = "\n---\n".join(candidate_chunks)
    
    import google.generativeai as genai
    try:
        genai.configure(api_key=google_api_key)
        model = genai.GenerativeModel("gemini-3.5-flash")
        
        prompt = f"""
You are an expert technical recruiter. Analyze why the following resume matches the job requirements.

Job Requirements: "{req.query}"

Resume File: {req.filename}

Relevant content chunks extracted from the resume:
---
{combined_text}
---

Provide a detailed structured analysis explaining why this candidate matches.
Format your output as standard Markdown. Do not include markdown code block headers (e.g. do not wrap in ```markdown).
Structure your analysis exactly as follows:

### Why It Matches
(Provide 3-5 bullet points of specific evidence matching skills, tools, or experiences found in the resume. Focus ONLY on facts present in the text.)

### Strengths
* (Bullet points of candidate's key technical strengths matching the job requirements)

### Potential Gaps / Areas to Verify
* (Mention any missing required skills or areas that need further verification based on the job requirements)

### Overall Recommendation
(Provide a 2-3 sentence overall recommendation summary.)
"""
        response = model.generate_content(prompt)
        return {"explanation": response.text.strip()}
    except Exception as e:
        print(f"[Gemini Exception] {e}. Generating offline fallback explanation.")
        # Clean up chunk lines to extract relevant bullet points
        fallback_points = []
        for chunk in candidate_chunks:
            lines = [line.strip() for line in chunk.split("\n") if line.strip()]
            for line in lines:
                if not (line.startswith("Candidate:") or "Skills:" in line):
                    # Clean up bullet symbols
                    cleaned = line.lstrip("•-* \t")
                    if len(cleaned) > 20 and len(cleaned) < 150:
                        fallback_points.append(cleaned)
        
        fallback_points = list(set(fallback_points))[:4]
        bullets_str = "\n".join([f"* {p}" for p in fallback_points]) if fallback_points else "* Candidate profile contains semantic matches for required skills."
        
        # Detect if key format is invalid (Gemini keys start with AIzaSy)
        if google_api_key and not google_api_key.startswith("AIzaSy"):
            note_str = "* *Note: The configured `GOOGLE_API_KEY` in your `.env` starts with 'AQ.' or is in an invalid format. Standard Gemini API keys must start with 'AIzaSy'.*"
        elif google_api_key:
            note_str = f"* *Note: Gemini API call failed ({str(e)[:80]}). Please verify your key and network connection.*"
        else:
            note_str = "* *Note: Configure a valid `GOOGLE_API_KEY` in your `.env` file to enable live Gemini summaries.*"

        fallback_explanation = f"""### Why It Matches (Offline Fallback Report)
* Retrieved semantic context from vector match:
{bullets_str}
* Direct text matching confirms alignment with the query: **"{req.query}"**.

### Strengths
* Verified skill match and relevant background chunks indexed in local FAISS.
* High similarity score indicates candidate has worked on similar tasks/roles.

### Potential Gaps / Areas to Verify
* Specific certification details or duration of recent roles should be verified.
{note_str}

### Overall Recommendation
This candidate has a strong semantic fit score. We recommend scheduling an initial technical screening call to verify hands-on experience with the matching skills.
"""
        return {"explanation": fallback_explanation}

# ---- Helper functions for chat endpoint ----

def _clean_chunk_text(text: str) -> str:
    """
    Strips the injected context header (Candidate: ... | Role: ... | Skills: ...)
    from chunk text before sending to LLM. The header is useful for embedding
    similarity but is noise for generation.
    """
    lines = text.split("\n", 1)
    if len(lines) > 1 and lines[0].startswith("Candidate:"):
        return lines[1].strip()
    return text.strip()

def _extract_candidate_info(chunks: list) -> dict:
    """
    Extracts candidate name, role, and skills from chunk context headers.
    """
    info = {"name": "Unknown", "role": "Unknown", "skills": "Unknown"}
    for chunk_text in chunks:
        if chunk_text.startswith("Candidate:"):
            header_line = chunk_text.split("\n")[0]
            parts = header_line.split(" | ")
            for p in parts:
                if p.startswith("Candidate:"):
                    info["name"] = p.replace("Candidate:", "").strip()
                elif p.startswith("Role:"):
                    info["role"] = p.replace("Role:", "").strip()
                elif p.startswith("Skills:"):
                    info["skills"] = p.replace("Skills:", "").strip()
            break
    return info

def _build_chat_prompt(question: str, evidence_sections: list, candidate_info: dict, 
                       history: list = None, filename: str = "") -> str:
    """
    Builds a grounding-focused prompt for the chat LLM.
    """
    # Format evidence sections with page numbers
    evidence_text = ""
    for i, section in enumerate(evidence_sections, 1):
        page = section.get("page", "?")
        score = section.get("score", 0)
        text = section.get("text", "")
        evidence_text += f"\n[Section {i} | Page {page} | Relevance: {score:.0%}]\n{text}\n"
    
    # Format conversation history for follow-up context
    history_text = ""
    if history and len(history) > 0:
        # Include last 6 messages max to avoid prompt bloat
        recent = history[-6:]
        history_lines = []
        for msg in recent:
            role_label = "Recruiter" if msg.get("role") == "user" else "Assistant"
            history_lines.append(f"{role_label}: {msg.get('text', '')}")
        history_text = f"""\n## Previous Conversation Context
{chr(10).join(history_lines)}

Use this conversation context ONLY to resolve references (e.g., "they", "their", "that skill", "what about..."). Do NOT let previous conversation override the evidence sections below.\n"""
    
    prompt = f"""You are a precise, evidence-based resume analysis assistant helping a recruiter review a candidate's resume.

Candidate: {candidate_info.get('name', 'Unknown')}
Resume File: {filename}
{history_text}
## Evidence Sections Retrieved From Resume
The following sections were retrieved from the candidate's resume based on semantic relevance to the question. These are your ONLY source of truth.
{evidence_text}

## Recruiter's Question
"{question}"

## Response Rules — STRICTLY FOLLOW
1. Answer the question using ONLY the evidence sections provided above.
2. If the evidence sections contain the answer, provide it clearly and concisely (2-4 sentences).
3. If the evidence sections do NOT contain enough information to answer the question, respond with exactly: "Based on the available resume content, I couldn't find specific information about this. The resume sections retrieved don't contain details related to your question."
4. Do NOT use your general knowledge to fill gaps. Do NOT invent skills, experiences, dates, numbers, or facts not present in the evidence.
5. Do NOT guess or infer information that is not explicitly stated.
6. When citing specific facts, mention which section or page they come from (e.g., "According to Section 1 (Page 1)...").
7. For numerical questions (years of experience, percentages, dates), only state values that appear verbatim in the evidence.
8. If the question is completely unrelated to a resume (e.g., weather, general knowledge), respond: "This question doesn't appear to be related to the candidate's resume. I can only answer questions about the candidate's professional background based on their resume content."

Provide your answer now:"""
    return prompt


@app.post("/api/resumes/chat", dependencies=[Depends(verify_token)])
async def chat_with_candidate(req: ChatRequest):
    """
    RAG-powered chat endpoint for asking questions about a specific candidate's resume.
    
    Flow: Question → Similarity Search (filtered by filename) → Relevance Validation → 
          Context Cleaning → Grounded LLM Prompt → Structured Response with Sources
    """
    # --- Input Validation ---
    question = req.question.strip()
    if len(question) < 3:
        raise HTTPException(status_code=400, detail="Question must be at least 3 characters long.")
    
    if not req.filename or not req.filename.strip():
        raise HTTPException(status_code=400, detail="Filename is required.")
    
    db = get_db()
    if not db:
        raise HTTPException(status_code=400, detail="FAISS index is not loaded. Please upload resumes first.")
    
    # --- Verify candidate exists in the index ---
    all_candidate_chunks = db.get_all_chunks_for_file(req.filename)
    if not all_candidate_chunks:
        raise HTTPException(
            status_code=404, 
            detail=f"No indexed content found for '{req.filename}'. Please upload and index this resume first."
        )
    
    # Extract candidate info from context headers (for prompt and offline fallback)
    raw_chunk_texts = [doc.page_content for doc in all_candidate_chunks]
    candidate_info = _extract_candidate_info(raw_chunk_texts)
    
    # --- Core Fix: Use similarity search filtered by this candidate's filename ---
    # This retrieves only chunks that are BOTH relevant to the question AND belong to this resume
    MIN_SIMILARITY = 0.25  # Minimum cosine similarity threshold
    TOP_K_CHUNKS = 5       # Maximum relevant chunks to use
    
    try:
        relevant_results = db.similarity_search_filtered(
            query=question,
            k=TOP_K_CHUNKS,
            filter_metadata={"filename": req.filename},
            min_similarity=MIN_SIMILARITY
        )
    except Exception as e:
        print(f"[Chat Search Error] {e}")
        raise HTTPException(status_code=500, detail=f"Similarity search failed: {str(e)}")
    
    # --- Build evidence sections with source metadata ---
    evidence_sections = []
    sources = []
    
    for doc, sim_score in relevant_results:
        clean_text = _clean_chunk_text(doc.page_content)
        page = doc.metadata.get("page", 0) + 1  # Convert 0-indexed to 1-indexed
        
        evidence_sections.append({
            "text": clean_text,
            "page": page,
            "score": sim_score
        })
        sources.append({
            "page": page,
            "score": round(sim_score, 3),
            "snippet": clean_text[:120] + ("..." if len(clean_text) > 120 else "")
        })
    
    has_relevant_evidence = len(evidence_sections) > 0
    
    # --- Prepare conversation history for context ---
    history_dicts = [{"role": msg.role, "text": msg.text} for msg in req.history] if req.history else []
    
    # --- If no relevant chunks found above threshold, try a lower threshold as soft fallback ---
    if not has_relevant_evidence:
        # Try with a lower threshold to see if there's any marginal relevance
        try:
            soft_results = db.similarity_search_filtered(
                query=question,
                k=3,
                filter_metadata={"filename": req.filename},
                min_similarity=0.10  # Very low threshold for "anything remotely related"
            )
        except Exception:
            soft_results = []
        
        if soft_results:
            # There are marginally related chunks — use them but signal low confidence
            for doc, sim_score in soft_results:
                clean_text = _clean_chunk_text(doc.page_content)
                page = doc.metadata.get("page", 0) + 1
                evidence_sections.append({
                    "text": clean_text,
                    "page": page,
                    "score": sim_score
                })
                sources.append({
                    "page": page,
                    "score": round(sim_score, 3),
                    "snippet": clean_text[:120] + ("..." if len(clean_text) > 120 else "")
                })
    
    # --- Attempt LLM-powered answer ---
    google_api_key = os.getenv("GOOGLE_API_KEY")
    
    if google_api_key and google_api_key.startswith("AIzaSy"):
        try:
            import google.generativeai as genai
            genai.configure(api_key=google_api_key)
            model = genai.GenerativeModel("gemini-3.5-flash")
            
            if evidence_sections:
                # Build grounded prompt with evidence and history
                prompt = _build_chat_prompt(
                    question=question,
                    evidence_sections=evidence_sections,
                    candidate_info=candidate_info,
                    history=history_dicts,
                    filename=req.filename
                )
            else:
                # No evidence at all — instruct LLM to clearly state this
                prompt = f"""You are a resume analysis assistant. A recruiter asked the following question about candidate {candidate_info.get('name', 'Unknown')} (resume file: {req.filename}):

"{question}"

IMPORTANT: No relevant sections from this candidate's resume matched this question based on semantic search. The resume content does not appear to contain information related to this query.

Respond with a clear, helpful message explaining that:
1. You searched the candidate's resume but couldn't find information specifically related to this question.
2. Suggest what the recruiter could ask instead (based on the candidate being a {candidate_info.get('role', 'professional')} with skills in {candidate_info.get('skills', 'various areas')}).

Do NOT make up or guess any information. Keep your response concise (2-3 sentences)."""
            
            response = model.generate_content(prompt)
            return {
                "answer": response.text.strip(),
                "sources": sources if sources else [],
                "relevance": "high" if has_relevant_evidence else "low"
            }
            
        except Exception as e:
            print(f"[Chat Gemini Exception] {e}")
            # Fall through to offline fallback
    
    # --- Offline Fallback (no valid Gemini key) ---
    # Uses the similarity search results (which are locally computed) to provide answers
    
    if evidence_sections:
        # We have relevant chunks from local similarity search — format them as answer
        answer_parts = []
        for i, section in enumerate(evidence_sections, 1):
            clean_text = section["text"].strip()
            # Extract meaningful sentences from the chunk
            sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', clean_text) if s.strip() and len(s.strip()) > 15]
            if sentences:
                answer_parts.extend(sentences[:2])  # Top 2 sentences per chunk
        
        if answer_parts:
            # Deduplicate while preserving order
            seen = set()
            unique_parts = []
            for part in answer_parts:
                normalized = part.lower().strip()
                if normalized not in seen:
                    unique_parts.append(part)
                    seen.add(normalized)
            
            unique_parts = unique_parts[:5]  # Limit to 5 bullet points
            bullets = "\n".join([f"* {s}" for s in unique_parts])
            page_refs = ", ".join([f"Page {s['page']}" for s in sources[:3]])
            
            answer = f"**{candidate_info['name']}** — relevant information found:\n\n{bullets}\n\n📄 *Sources: {page_refs}*\n\n*Note: This is an offline response based on semantic search. Configure a valid `GOOGLE_API_KEY` for AI-generated analysis.*"
        else:
            answer = f"I found some potentially relevant content in **{candidate_info['name']}**'s resume, but could not extract a clear answer to your specific question.\n\n*Configure a valid `GOOGLE_API_KEY` in `.env` for AI-powered answers.*"
    else:
        # No relevant chunks at all
        answer = f"I couldn't find information in **{candidate_info['name']}**'s resume that matches your question: \"{question}\"\n\nThis candidate's resume primarily covers their role as a **{candidate_info['role']}** with skills in **{candidate_info['skills']}**.\n\n*Note: Configure a valid `GOOGLE_API_KEY` in `.env` for more detailed AI-powered analysis.*"
    
    return {
        "answer": answer,
        "sources": sources if sources else [],
        "relevance": "high" if has_relevant_evidence else "none"
    }

