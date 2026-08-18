import os
import sys
import warnings

# Suppress third-party warnings and HuggingFace tokenizer parallelism warnings
warnings.filterwarnings("ignore")
os.environ["TOKENIZERS_PARALLELISM"] = "false"

from dotenv import load_dotenv

# Load env variables from .env file
load_dotenv()

# Add project root to python path to import generate_sample_pdfs and src modules easily
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.append(project_root)

from src.document_loader import load_resumes
from src.embeddings import get_embedding_model
from src.vector_store import build_vector_store, load_vector_store
from src.retriever import retrieve_and_rank_resumes

def check_and_prepare_resumes(resumes_dir: str):
    """
    Checks if the resumes directory exists and contains PDF files.
    If not, automatically generates sample resumes.
    
    Args:
        resumes_dir: Path to the directory for PDF resumes.
    """
    pdf_exists = False
    if os.path.exists(resumes_dir):
        pdf_exists = any(f.endswith(".pdf") for f in os.listdir(resumes_dir))
        
    if not pdf_exists:
        print(f"\n[Info] Resumes directory '{resumes_dir}' is empty or does not exist.")
        print("[Info] Automatically generating sample resumes to help you get started...")
        try:
            from generate_sample_pdfs import main as run_sample_generator
            run_sample_generator()
        except ImportError:
            print("[Error] Could not import generate_sample_pdfs.py. Please make sure it is in the project root.")
            sys.exit(1)
        except Exception as e:
            print(f"[Error] Failed to generate sample resumes: {e}")
            sys.exit(1)

def explain_matches_with_gemini(query: str, ranked_results: list, api_key: str):
    """
    Uses the Google Gemini API to generate explanation for the matching resumes.
    
    Args:
        query: User job requirement query.
        ranked_results: List of grouped and ranked resume dictionaries.
        api_key: Google Gemini API key.
    """
    import google.generativeai as genai
    
    print("\n[AI] Configuring Google Gemini API...")
    genai.configure(api_key=api_key)
    
    # Using the standard fast model (gemini-3.5-flash is active in 2026)
    model = genai.GenerativeModel("gemini-3.5-flash")
    
    print("\n==========================================")
    print("           AI MATCH EXPLANATIONS           ")
    print("==========================================\n")
    
    for idx, result in enumerate(ranked_results, 1):
        filename = result["filename"]
        print(f"Resume: {filename}")
        
        # Combine text from all retrieved chunks for LLM context
        combined_text = "\n---\n".join([c["text"] for c in result["chunks"]])
        
        prompt = f"""
You are an expert technical recruiter. Analyze why the following resume matches the job requirements.

Job Requirements: "{query}"

Resume File: {filename}

Relevant content chunks extracted from the resume:
---
{combined_text}
---

Provide a brief, concise bulleted list of 3-5 specific points explaining why this candidate matches the requirements based ONLY on the provided text.
Include skills, tools, or experiences that match.
Your response MUST start with "Why it matches:\n". Do not include any introductory comments, greetings, or conclusions.
"""
        try:
            response = model.generate_content(prompt)
            # Display result
            print(response.text.strip())
        except Exception as e:
            print(f"Error generating explanation for '{filename}': {e}")
        print("-" * 50)

LOCAL_ROLE_EXPANSIONS = {
    "devops": "DevOps Engineer, Cloud Infrastructure, AWS, Docker, Kubernetes, CI/CD, Terraform, Jenkins, Ansible, Linux, Bash, CloudFormation",
    "devops engineer": "DevOps Engineer, Cloud Infrastructure, AWS, Docker, Kubernetes, CI/CD, Terraform, Jenkins, Ansible, Linux, Bash, CloudFormation",
    "qa": "QA Engineer, Automation Tester, Selenium, PyTest, JIRA, Python, Manual Testing, Regression Testing, CI/CD, Git, test cases",
    "qa engineer": "QA Engineer, Automation Tester, Selenium, PyTest, JIRA, Python, Manual Testing, Regression Testing, CI/CD, Git, test cases",
    "qa automation": "QA Engineer, Automation Tester, Selenium, PyTest, JIRA, Python, Manual Testing, Regression Testing, CI/CD, Git, test cases",
    "mobile developer": "Mobile Developer, Swift, iOS, SwiftUI, UIKit, Xcode, Cocoapods, REST API, App Store Connect, mobile design",
    "ios developer": "Mobile Developer, Swift, iOS, SwiftUI, UIKit, Xcode, Cocoapods, REST API, App Store Connect, mobile design",
    "android developer": "Mobile Developer, Android Developer, Kotlin, Java, Android Studio, SDK, Gradle",
    "cyber security": "Cyber Security Analyst, Pentesting, Network Security, Vulnerability Assessment, Wireshark, Metasploit, Firewalls, Cryptography, CISSP, CEH, Linux",
    "cybersecurity": "Cyber Security Analyst, Pentesting, Network Security, Vulnerability Assessment, Wireshark, Metasploit, Firewalls, Cryptography, CISSP, CEH, Linux",
    "cyber security analyst": "Cyber Security Analyst, Pentesting, Network Security, Vulnerability Assessment, Wireshark, Metasploit, Firewalls, Cryptography, CISSP, CEH, Linux",
    "ui ux": "UI/UX Designer, Product Designer, Figma, Adobe XD, User Research, Wireframing, Prototyping, Visual Design, User Testing",
    "ui/ux": "UI/UX Designer, Product Designer, Figma, Adobe XD, User Research, Wireframing, Prototyping, Visual Design, User Testing",
    "ui/ux designer": "UI/UX Designer, Product Designer, Figma, Adobe XD, User Research, Wireframing, Prototyping, Visual Design, User Testing",
    "python developer": "Python Developer, Backend Engineer, FastAPI, Django, Flask, SQL, REST APIs, PostgreSQL, Docker, Git, Pytest",
    "frontend developer": "Frontend Developer, UI Engineer, React, JavaScript, HTML, CSS, Tailwind CSS, Responsive Design, Webpack, UI/UX",
    "machine learning": "Machine Learning Engineer, Data Scientist, Python, Scikit-Learn, TensorFlow, NLP, SQL, Pandas, NumPy, Deep Learning",
    "data scientist": "Data Scientist, Machine Learning Engineer, Python, Scikit-Learn, TensorFlow, NLP, SQL, Pandas, NumPy, Data Visualization"
}

def expand_query_with_gemini(query: str, api_key: str) -> str:
    """
    Uses Google Gemini API to translate a simple role name or requirement
    into a set of typical skills, technologies, and terms associated with it.
    """
    import google.generativeai as genai
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-3.5-flash")
    
    prompt = f"""
Given the job role/requirement query: "{query}"
Expand it into a search query containing standard required skills, technologies, databases, frameworks, or tools associated with this role.
Format the output as a single comma-separated list of keywords and descriptive phrases.
Do not include any greeting, introduction, markdown code block formatting, or conversational filler. Return ONLY the keywords.
"""
    try:
        response = model.generate_content(prompt)
        expanded = response.text.strip()
        if expanded:
            return expanded
    except Exception as e:
        print(f"Warning: Gemini query expansion failed ({e}). Using raw query.")
    return query

def main():
    print("==========================================")
    print("      Resume Retrieval Platform (RAG)     ")
    print("==========================================\n")
    
    resumes_dir = "resumes"
    db_dir = os.path.join("data", "faiss_index")
    
    # 1. Check and prepare resumes folder (generate samples if empty)
    check_and_prepare_resumes(resumes_dir)
    
    # 2. Initialize embedding model
    try:
        embeddings = get_embedding_model()
    except Exception as e:
        print(f"\n[Critical Error] Failed to load embedding model: {e}")
        print("Please check your python environment and internet connection (needed for initial model download).")
        return
        
    # 3. Load or build vector store
    vector_db = None
    if os.path.exists(db_dir) and os.listdir(db_dir):
        print(f"\nFound existing FAISS index at '{db_dir}'. Loading...")
        try:
            loaded_db = load_vector_store(db_dir, embeddings)
            
            # Auto-Rebuild logic: Check if files in database match files in resumes/ folder
            filenames_in_db = set(
                doc.metadata.get("filename") 
                for doc in loaded_db.docstore._dict.values() 
                if doc.metadata and doc.metadata.get("filename")
            )
            filenames_in_folder = set(
                f for f in os.listdir(resumes_dir) 
                if f.endswith(".pdf")
            )
            
            if filenames_in_db != filenames_in_folder:
                print(f"\n[Auto-Rebuild] Files in resumes/ folder do not match database index.")
                print(f"  Folder has {len(filenames_in_folder)} files: {filenames_in_folder}")
                print(f"  Database has {len(filenames_in_db)} files: {filenames_in_db}")
                print("Rebuilding FAISS index to synchronize files...")
                vector_db = None
            else:
                vector_db = loaded_db
        except Exception as e:
            print(f"Warning: Failed to load or validate existing index: {e}")
            print("Rebuilding index from scratch...")
            vector_db = None
            
    if vector_db is None:
        print(f"\nBuilding new FAISS index at '{db_dir}'...")
        documents = load_resumes(resumes_dir)
        if not documents:
            print("[Error] No valid resume documents could be loaded. Cannot build search index.")
            return
        try:
            vector_db = build_vector_store(documents, embeddings, db_dir)
        except Exception as e:
            print(f"\n[Critical Error] Failed to build vector store: {e}")
            return
            
    print("\nSystem ready! You can now search for candidates.")
    
    # 4. Search CLI loop
    while True:
        try:
            query = input("\nEnter job requirement (or press Enter to exit): ").strip()
            if not query:
                print("Exiting. Goodbye!")
                break
                
            # Query Expansion Logic
            expanded_query = query
            query_lower = query.lower().strip()
            google_api_key = os.getenv("GOOGLE_API_KEY")
            
            # 1. Try local dictionary expansion
            if query_lower in LOCAL_ROLE_EXPANSIONS:
                expanded_query = LOCAL_ROLE_EXPANSIONS[query_lower]
                print(f"\n[Query Expansion] Expanded role '{query}' to expected skills:\n  -> {expanded_query}")
            # 2. Try Gemini AI expansion for custom roles if API key is present
            elif google_api_key:
                print(f"\n[Query Expansion] Expanding custom role '{query}' using Gemini...")
                expanded_query = expand_query_with_gemini(query, google_api_key)
                print(f"[Query Expansion] Expanded query:\n  -> {expanded_query}")
                
            print(f"\nSearching for resumes matching: '{query}'...")
            
            # Retrieve top 5 matching resumes (can retrieve up to 15 chunks to group)
            ranked_results = retrieve_and_rank_resumes(expanded_query, vector_db, top_n_resumes=5, chunk_fetch_k=15)
            
            if not ranked_results:
                print("\nNo matching resumes found.")
                continue
                
            print("\n==========================================")
            print("             RETRIEVAL RESULTS            ")
            print("==========================================\n")
            
            for idx, result in enumerate(ranked_results, 1):
                filename = result["filename"]
                score = result["score"]
                
                print(f"Rank {idx}")
                print(f"Resume: {filename}")
                print(f"Similarity Score: {score:.4f}")
                print("\nRelevant Content:")
                
                # Print each matched chunk's content
                for c_idx, chunk in enumerate(result["chunks"], 1):
                    # Clean up spacing for nice display
                    clean_text = " ".join(chunk["text"].split())
                    print(f"  [Page {chunk['page'] + 1} | Chunk Similarity: {chunk['score']:.4f}]")
                    print(f"  {clean_text[:300]}...")
                print("-" * 50)
                
            # Optional LLM explanations
            google_api_key = os.getenv("GOOGLE_API_KEY")
            if google_api_key:
                explain_opt = input("\nWould you like to generate AI match explanations using Gemini? (y/n): ").strip().lower()
                if explain_opt == 'y':
                    explain_matches_with_gemini(query, ranked_results, google_api_key)
            else:
                print("\n[AI Info] Configure GOOGLE_API_KEY in your .env file to enable AI explanations of matches.")
                
        except KeyboardInterrupt:
            print("\nExiting. Goodbye!")
            break
        except Exception as e:
            print(f"\nAn error occurred during search execution: {e}")

if __name__ == "__main__":
    main()
