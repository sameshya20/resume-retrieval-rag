import os
import glob
from typing import List
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader
import docx2txt

def load_resumes(resumes_dir: str) -> List[Document]:
    """
    Loads all PDF and DOCX resumes from the specified directory and extracts their content.
    For each page in a resume, creates a Document object with custom metadata.
    
    Args:
        resumes_dir: Path to the directory containing PDF and DOCX resumes.
        
    Returns:
        A list of LangChain Document objects.
    """
    if not os.path.exists(resumes_dir):
        print(f"Warning: Directory '{resumes_dir}' does not exist.")
        return []
        
    # Find all PDF and DOCX files
    files = []
    for ext in ("*.pdf", "*.docx", "*.PDF", "*.DOCX"):
        files.extend(glob.glob(os.path.join(resumes_dir, ext)))
    # Remove duplicates
    files = sorted(list(set(files)))
    
    if not files:
        print(f"Warning: No PDF or DOCX files found in '{resumes_dir}'.")
        return []
        
    documents = []
    for filepath in files:
        filename = os.path.basename(filepath)
        print(f"Loading {filename}...")
        try:
            if filename.lower().endswith(".pdf"):
                loader = PyPDFLoader(filepath)
                pages = loader.load()
                
                valid_pages_count = 0
                for page in pages:
                    # Add filename to metadata explicitly
                    page.metadata["filename"] = filename
                    page.metadata["source"] = filepath
                    
                    # Verify that page has text content
                    if page.page_content and page.page_content.strip():
                        documents.append(page)
                        valid_pages_count += 1
                        
                if valid_pages_count == 0:
                    print(f"Warning: No text could be extracted from '{filename}'. The file may be empty or scanned.")
                else:
                    print(f"Successfully loaded {valid_pages_count} page(s) from '{filename}'.")
            
            elif filename.lower().endswith(".docx"):
                text = docx2txt.process(filepath)
                if text and text.strip():
                    doc = Document(
                        page_content=text,
                        metadata={
                            "filename": filename,
                            "source": filepath,
                            "page": 0
                        }
                    )
                    documents.append(doc)
                    print(f"Successfully loaded DOCX resume '{filename}'.")
                else:
                    print(f"Warning: No text could be extracted from '{filename}'. File may be empty.")
                    
        except Exception as e:
            print(f"Error loading resume '{filename}': {e}")
            
    return documents

