# Resume Retrieval Platform using RAG

A simple, beginner-friendly Resume Retrieval platform built using the Retrieval-Augmented Generation (RAG) architecture. It allows you to search through a local folder of PDF resumes using natural language job requirements.

## 🚀 How RAG Works in this Project

1. **Ingestion**: The system scans the `resumes/` folder and extracts text from each page of the PDF resumes using `PyPDFLoader`.
2. **Chunking**: To make semantic searches more precise, it breaks down the long text pages into smaller, overlapping chunks (500 characters with 50-character overlap) using `RecursiveCharacterTextSplitter`.
3. **Embedding**: It passes these text chunks to a local machine learning model (`sentence-transformers/all-MiniLM-L6-v2`) which translates each chunk into a 384-dimensional mathematical vector representing its semantic meaning.
4. **Vector Store**: The system stores these vector embeddings alongside the original text and resume metadata (filename, page number) in a **FAISS** (Facebook AI Similarity Search) index saved locally on disk.
5. **Retrieval**: When you input a job requirement, it embeds the query and runs a Cosine Similarity search against FAISS to pull the most relevant chunks.
6. **Grouping & Ranking**: Since a resume might have multiple relevant sections (chunks), the retriever groups matching chunks by their parent resume, ranks the resumes by their highest-scoring chunk, and formats the output.
7. **AI Explanation (Optional)**: If you provide a Google Gemini API key, it passes the retrieved relevant chunks and job query to the LLM to generate a concise summary explaining why the resume fits the role.

---

## 📁 Project Architecture

```text
resume-rag/
│
├── resumes/                   # Place PDF resumes here (automatically created if empty)
│   ├── resume_john_doe.pdf
│   ├── resume_priya_sharma.pdf
│   └── resume_jane_smith.pdf
│
├── data/
│   └── faiss_index/           # Local FAISS index files (index.faiss, index.pkl)
│
├── src/
│   ├── document_loader.py     # PDF text extraction and metadata parser
│   ├── embeddings.py          # Embedding model loader (Sentence Transformers)
│   ├── vector_store.py        # Recursive text splitter and FAISS index builder/loader
│   ├── retriever.py           # Similarity query handler and resume grouping logic
│   └── main.py                # Command-line interface and system orchestrator
│
├── generate_sample_pdfs.py    # Generates mockup resumes for immediate testing
├── requirements.txt           # Python library dependencies
├── .env.example               # Template for environment configurations
└── README.md                  # This file
```

---

## 🛠️ Installation & Setup

### 1. Prerequisites
Ensure you have Python 3.8 to 3.11 installed.

### 2. Clone/Copy the Code
Place the project files in your workspace directory (e.g. `d:/resumeretrieval`).

### 3. Install Dependencies
Install all required libraries using pip:
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables (Optional)
If you want to use the optional Gemini AI explanations for matches:
1. Copy `.env.example` to `.env`.
2. Add your Google Gemini API key:
   ```env
   GOOGLE_API_KEY=your_actual_api_key_here
   ```
If you omit the key, the RAG search runs completely offline and local, and simply skips the optional AI explanation.

---

## 💻 How to Run

### 1. Generate Sample Resumes (Optional)
If you do not have PDF resumes on hand, run the sample generator script to create three mock profiles (`resume_john_doe.pdf`, `resume_priya_sharma.pdf`, and `resume_jane_smith.pdf`) in the `resumes/` folder:
```bash
python generate_sample_pdfs.py
```
*(Note: If you run the main application and `resumes/` is empty or missing, this script will run automatically to make onboarding seamless).*

### 2. Run the Retrieval CLI
Run the main program:
```bash
python src/main.py
```

Upon launching, the system will:
- Check for PDF resumes in the `resumes/` folder.
- Detect if a local FAISS index exists.
- If it doesn't, it will read the PDFs, chunk the text, generate embeddings, and build the FAISS index (saving it to `data/faiss_index/`).
- If the index does exist, it will load it instantly from disk.
- Enter an interactive search loop.

---

## ⚙️ Customization Guide

### How to Modify the Number of Retrieved Resumes
By default, the application returns the **top 5** matching resumes and inspects the **top 15** raw chunks for grouping.
You can adjust these parameters by opening `src/main.py` and modifying the `retrieve_and_rank_resumes` function call:
```python
# Change top_n_resumes to control the number of ranked resumes returned
# Change chunk_fetch_k to control how many raw database chunks are evaluated before grouping
ranked_results = retrieve_and_rank_resumes(query, vector_db, top_n_resumes=5, chunk_fetch_k=15)
```

### How to Replace the Embedding Model Later
If you want to upgrade the embedding model to a larger model (e.g., `BAAI/bge-small-en-v1.5` or an OpenAI embedding model):
1. Open `src/embeddings.py`.
2. Modify the `model_name` parameter in `get_embedding_model()`:
   ```python
   def get_embedding_model() -> HuggingFaceEmbeddings:
       # Replace with your desired HuggingFace model path
       model_name = "BAAI/bge-small-en-v1.5"
       ...
   ```
3. *Note*: Changing the embedding model changes the vector dimensions. When you change models, delete the `data/faiss_index/` directory to force the system to rebuild the database using the new model.
