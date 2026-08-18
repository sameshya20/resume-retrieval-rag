from langchain_huggingface import HuggingFaceEmbeddings

def get_embedding_model() -> HuggingFaceEmbeddings:
    """
    Initializes and returns the local embedding model sentence-transformers/all-MiniLM-L6-v2.
    Loads it using langchain-huggingface.
    
    Returns:
        HuggingFaceEmbeddings instance.
    """
    model_name = "sentence-transformers/all-MiniLM-L6-v2"
    print(f"Loading embedding model '{model_name}'...")
    
    try:
        embeddings = HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={'device': 'cpu'},            # Enforce CPU to ensure compatibility across machines
            encode_kwargs={'normalize_embeddings': True} # Normalize to output clean cosine similarity scores
        )
        return embeddings
    except Exception as e:
        print(f"Error loading embedding model: {e}")
        raise e
