import logging
from typing import List

class RetrieverModule:
    def __init__(self):
        self.kg = None
        
    def set_kg(self, kg):
        self.kg = kg
        
    def assemble_context(self, query: str, top_k: int = 5) -> str:
        if not self.kg:
            return ""
        
        try:
            results = self.kg.collection.query(
                query_texts=[query],
                n_results=top_k
            )
            
            context_parts = []
            if results and results.get("documents") and len(results["documents"]) > 0:
                docs = results["documents"][0]
                metadatas = results["metadatas"][0] if results.get("metadatas") else []
                for i, doc_text in enumerate(docs):
                    meta = metadatas[i] if i < len(metadatas) else {}
                    case_name = meta.get("case_name", "Unknown Case")
                    context_parts.append(f"--- Case: {case_name} ---\n{doc_text}\n")
                    
            return "\n".join(context_parts)
        except Exception as e:
            logging.error(f"Error during semantic search retrieval: {e}")
            return ""


