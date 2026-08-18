from typing import List, Dict, Any
from src.vector_store import SimpleVectorStore

def retrieve_and_rank_resumes(
    query: str, 
    vector_db: SimpleVectorStore, 
    top_n_resumes: int = 5, 
    chunk_fetch_k: int = 15
) -> List[Dict[str, Any]]:
    """
    Queries the FAISS vector database for chunks matching the user's query,
    groups the results by resume filename, ranks the resumes based on the
    highest chunk score, and returns the top matching resumes.
    
    Args:
        query: User job requirement query.
        vector_db: The loaded FAISS vector store.
        top_n_resumes: Number of top resumes to return.
        chunk_fetch_k: Number of raw chunks to retrieve before grouping.
        
    Returns:
        A list of dictionaries containing ranked resume details.
    """
    # 1. Retrieve raw chunks with distance scores
    # Since FAISS is configured with Cosine strategy, score is Cosine Distance (1.0 - similarity)
    try:
        raw_results = vector_db.similarity_search_with_score(query, k=chunk_fetch_k)
    except Exception as e:
        print(f"Error during similarity search: {e}")
        return []
        
    if not raw_results:
        return []
        
    # 2. Group chunks by resume filename
    grouped_resumes: Dict[str, Dict[str, Any]] = {}
    
    for doc, distance in raw_results:
        metadata = doc.metadata
        filename = metadata.get("filename", "unknown_resume.pdf")
        source = metadata.get("source", "")
        page = metadata.get("page", 0)
        
        # Calculate similarity score: cosine_similarity = 1.0 - cosine_distance
        similarity_score = max(0.0, min(1.0, 1.0 - distance))
        
        chunk_info = {
            "text": doc.page_content,
            "page": page,
            "score": similarity_score
        }
        
        if filename not in grouped_resumes:
            grouped_resumes[filename] = {
                "filename": filename,
                "source": source,
                "score": similarity_score, # Set initial max score
                "chunks": [chunk_info]
            }
        else:
            grouped_resumes[filename]["chunks"].append(chunk_info)
            # Update overall resume score to be the maximum score of its retrieved chunks
            if similarity_score > grouped_resumes[filename]["score"]:
                grouped_resumes[filename]["score"] = similarity_score
                
    # 3. Filter out resumes that have 0.0 similarity score (no match) and sort by score descending
    ranked_resumes = [r for r in grouped_resumes.values() if r["score"] > 0.0]
    ranked_resumes.sort(key=lambda x: x["score"], reverse=True)
    
    # 4. Limit to top_n_resumes
    return ranked_resumes[:top_n_resumes]
