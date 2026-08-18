import os
import pickle
import numpy as np
from typing import List, Dict, Any, Tuple
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

class SimpleDocstore:
    def __init__(self, documents: List[Document]):
        self._dict = {str(i): doc for i, doc in enumerate(documents)}

class SimpleVectorStore:
    def __init__(self, documents: List[Document], embeddings_list: List[List[float]], embeddings_model):
        self.documents = documents
        self.embeddings_list = np.array(embeddings_list, dtype=np.float32)
        self.embeddings_model = embeddings_model
        self.docstore = SimpleDocstore(documents)

    @classmethod
    def from_documents(cls, documents: List[Document], embedding, **kwargs):
        texts = [doc.page_content for doc in documents]
        embeddings_list = embedding.embed_documents(texts)
        return cls(documents, embeddings_list, embedding)

    def similarity_search_with_score(self, query: str, k: int = 4) -> List[Tuple[Document, float]]:
        query_embedding = np.array(self.embeddings_model.embed_query(query), dtype=np.float32)
        norm_query = np.linalg.norm(query_embedding)
        if norm_query > 0:
            query_embedding = query_embedding / norm_query
            
        similarities = np.dot(self.embeddings_list, query_embedding)
        distances = 1.0 - similarities
        
        fetch_k = min(k, len(self.documents))
        if fetch_k <= 0:
            return []
            
        top_k_indices = np.argsort(distances)[:fetch_k]
        
        results = []
        for idx in top_k_indices:
            results.append((self.documents[idx], float(distances[idx])))
        return results

    def similarity_search_filtered(
        self, 
        query: str, 
        k: int = 5, 
        filter_metadata: Dict[str, Any] = None,
        min_similarity: float = 0.25
    ) -> List[Tuple[Document, float]]:
        """
        Performs similarity search with optional metadata filtering and minimum similarity threshold.
        Returns results as (Document, similarity_score) where similarity_score is 0.0 to 1.0.
        
        Args:
            query: The search query string.
            k: Maximum number of results to return.
            filter_metadata: Dict of metadata key-value pairs to filter by (e.g. {"filename": "resume.pdf"}).
            min_similarity: Minimum cosine similarity threshold (0.0 to 1.0). Chunks below this are excluded.
            
        Returns:
            List of (Document, similarity_score) tuples, sorted by similarity descending.
        """
        query_embedding = np.array(self.embeddings_model.embed_query(query), dtype=np.float32)
        norm_query = np.linalg.norm(query_embedding)
        if norm_query > 0:
            query_embedding = query_embedding / norm_query
            
        similarities = np.dot(self.embeddings_list, query_embedding)
        
        # Build candidate list with filtering
        candidates = []
        for idx in range(len(self.documents)):
            doc = self.documents[idx]
            sim_score = float(similarities[idx])
            
            # Apply metadata filter
            if filter_metadata:
                match = all(
                    doc.metadata.get(key) == value 
                    for key, value in filter_metadata.items()
                )
                if not match:
                    continue
                    
            # Apply minimum similarity threshold
            if sim_score < min_similarity:
                continue
                
            candidates.append((doc, sim_score))
        
        # Sort by similarity descending and limit to k
        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates[:k]

    def get_all_chunks_for_file(self, filename: str) -> List[Document]:
        """
        Returns all document chunks belonging to a specific file.
        Used as fallback when similarity search yields no results.
        
        Args:
            filename: The filename to filter by.
            
        Returns:
            List of Document objects for that file.
        """
        return [
            doc for doc in self.documents 
            if doc.metadata.get("filename") == filename
        ]

    def save_local(self, folder_path: str):
        os.makedirs(folder_path, exist_ok=True)
        data = {
            "documents": self.documents,
            "embeddings_list": self.embeddings_list
        }
        with open(os.path.join(folder_path, "index.pkl"), "wb") as f:
            pickle.dump(data, f)
        # Create a dummy index.faiss file to prevent file-not-found checks in existing code
        with open(os.path.join(folder_path, "index.faiss"), "w") as f:
            f.write("local_vector_store")

    @classmethod
    def load_local(cls, folder_path: str, embeddings, **kwargs):
        pkl_path = os.path.join(folder_path, "index.pkl")
        if not os.path.exists(pkl_path):
            raise FileNotFoundError(f"Pickle index file not found at {pkl_path}")
        with open(pkl_path, "rb") as f:
            data = pickle.load(f)
        return cls(data["documents"], data["embeddings_list"], embeddings)

def extract_resume_context(text: str):
    """
    Extracts the Candidate Name, Role, and Skills list from the resume text.
    Assumes standard resume layouts where Name is on line 1, Role is on line 2,
    and a skills section is present.
    """
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    name = "Unknown"
    role = "Unknown"
    skills = "Unknown"
    
    if len(lines) > 0:
        name = lines[0]
    if len(lines) > 1:
        role = lines[1]
        
    for i, line in enumerate(lines):
        line_lower = line.lower()
        if "skills" in line_lower:
            # Try to split by colon if present
            if ":" in line:
                skills_part = line.split(":", 1)[1].strip()
            else:
                idx = line_lower.find("skills")
                skills_part = line[idx + len("skills"):].strip()
                skills_part = skills_part.lstrip(",:- \t")
            
            # If no skills list on the same line, check the next line
            if not skills_part and i + 1 < len(lines):
                skills_part = lines[i + 1].strip()
                
            if skills_part:
                skills = skills_part
                break
                
    return name, role, skills

def build_vector_store(
    documents: List[Document], 
    embeddings, 
    store_path: str
) -> SimpleVectorStore:
    """
    Splits the given documents into chunks, enriches them with contextual candidate
    profile details, generates embeddings, builds a vector index with Cosine similarity,
    and saves it locally.
    
    Args:
        documents: List of LangChain Document objects.
        embeddings: The embedding model instance.
        store_path: Directory path to save the index.
        
    Returns:
        The built SimpleVectorStore vector store.
    """
    if not documents:
        raise ValueError("Cannot build vector store with empty documents list.")
        
    # 1. Group pages by filename to extract context from the first page of each resume
    resume_contexts: Dict[str, Dict[str, str]] = {}
    for doc in documents:
        filename = doc.metadata.get("filename", "")
        if filename and filename not in resume_contexts:
            name, role, skills = extract_resume_context(doc.page_content)
            resume_contexts[filename] = {
                "name": name,
                "role": role,
                "skills": skills
            }
            
    # 2. Text Chunking: chunk_size=500, chunk_overlap=50
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        length_function=len,
        add_start_index=True
    )
    
    chunks = text_splitter.split_documents(documents)
    
    # 3. Prepend Name, Role, and Skills context header to each chunk
    for chunk in chunks:
        filename = chunk.metadata.get("filename", "")
        context = resume_contexts.get(filename, {"name": "Unknown", "role": "Unknown", "skills": "Unknown"})
        
        header = f"Candidate: {context['name']} | Role: {context['role']} | Skills: {context['skills']}\n"
        chunk.page_content = header + chunk.page_content
        
    print(f"Split {len(documents)} document page(s) into {len(chunks)} chunks with context injection.")
    
    # 4. Build custom vector store using Cosine strategy
    print("Generating embeddings and building vector index...")
    vector_db = SimpleVectorStore.from_documents(
        documents=chunks,
        embedding=embeddings
    )
    
    # 5. Save index to store_path
    os.makedirs(store_path, exist_ok=True)
    vector_db.save_local(store_path)
    print(f"Index successfully saved to '{store_path}'.")
    return vector_db

def load_vector_store(store_path: str, embeddings) -> SimpleVectorStore:
    """
    Loads an existing vector store from disk.
    
    Args:
        store_path: Directory path of the saved index.
        embeddings: The embedding model instance.
        
    Returns:
        The loaded SimpleVectorStore.
    """
    faiss_file = os.path.join(store_path, "index.faiss")
    pkl_file = os.path.join(store_path, "index.pkl")
    
    if not (os.path.exists(faiss_file) and os.path.exists(pkl_file)):
        raise FileNotFoundError(f"Vector index files not found in '{store_path}'.")
        
    print(f"Loading existing vector index from '{store_path}'...")
    vector_db = SimpleVectorStore.load_local(
        folder_path=store_path, 
        embeddings=embeddings
    )
    return vector_db
