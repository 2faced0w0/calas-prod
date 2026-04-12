import os
import chromadb
from typing import Dict, List, Optional
import logging
import re

class CaseRecord:
    def __init__(self, case_id: str, case_name: str, year: int, court: str, holding: str, status: str, text: str = "", filename: str = ""):
        self.case_id = case_id
        self.case_name = case_name
        self.year = year
        self.court = court
        self.holding = holding
        self.status = status
        self.text = text if text else holding
        self.filename = filename

DATA_DIR = os.getenv("DATA_DIR", "D:\\context aware legal ai\\data")

class LegalKnowledgeGraph:
    def __init__(self, persist_directory: str = os.path.join(DATA_DIR, "chroma_kg")):
        os.makedirs(persist_directory, exist_ok=True)
        self.client = chromadb.PersistentClient(path=persist_directory)
        self.collection = self.client.get_or_create_collection(
            name="legal_cases",
            metadata={"hnsw:space": "cosine"}
        )
        self.edges_collection = self.client.get_or_create_collection(name="case_edges")

    def add_case(self, record: CaseRecord) -> None:
        self.collection.upsert(
            documents=[record.text],
            metadatas=[{
                "case_name": record.case_name,
                "year": record.year,
                "court": record.court,
                "holding": record.holding,
                "status": record.status,
                "filename": record.filename,
                "normalized_name": self._normalize_case_name(record.case_name)
            }],
            ids=[record.case_id]
        )
        
    def add_relationship(self, source_id: str, target_id: str, relationship_type: str = "CITES"):
        edge_id = f"{source_id}_{target_id}_{relationship_type}"
        self.edges_collection.upsert(
            documents=[f"{source_id} {relationship_type} {target_id}"],
            metadatas=[{
                "source": source_id,
                "target": target_id,
                "type": relationship_type
            }],
            ids=[edge_id]
        )

    def _normalize_case_name(self, case_name: str) -> str:
        # Standardize for deterministic comparison
        s = case_name.lower().strip()
        s = re.sub(r'\s+v\.?\s+|\s+vs\.?\s+', ' v ', s)
        # Strip common legal stopwords to make it more robust against minor mismatches
        s = re.sub(r'\b(ltd|limited|pvt|private|dr|m/s|mr|mrs|shri|smt|the|corp|corporation)\b', '', s)
        s = re.sub(r'[^a-z0-9\s]', '', s) # Strip remaining punctuation
        s = re.sub(r'\s+', ' ', s).strip()
        return s

    def verify_citation_exists(self, case_name: str) -> bool:
        target = self._normalize_case_name(case_name)
        if not target: return False
        
        # First naive check via metadata
        results = self.collection.get(where={"normalized_name": target})
        if results and results.get("ids", []) and len(results["ids"]) > 0:
            return True
            
        # Fallback to fuzzy core matching over existing nodes
        all_cases = self.get_all_cases()
        parts = target.split(' v ')
        if len(parts) == 2:
            p1_core = set(parts[0].split())
            p2_core = set(parts[1].split())
            if not p1_core or not p2_core: return False
            
            best_score = 0
            for known in all_cases:
                k_name = self._normalize_case_name(known['case_name'])
                k_parts = k_name.split(' v ')
                if len(k_parts) == 2:
                    kp1_core = set(k_parts[0].split())
                    kp2_core = set(k_parts[1].split())
                    score_forward = len(p1_core.intersection(kp1_core)) + len(p2_core.intersection(kp2_core))
                    score_reverse = len(p1_core.intersection(kp2_core)) + len(p2_core.intersection(kp1_core))
                    max_score = max(score_forward, score_reverse)
                    if max_score > best_score and max_score >= 2:
                        return True
        return False
        
    def get_case(self, case_id: str) -> Optional[Dict]:
        results = self.collection.get(ids=[case_id], include=["metadatas", "documents"])
        if results and results.get("ids") and len(results["ids"]) > 0:
            meta = results["metadatas"][0]
            return {
                "case_id": case_id,
                "case_name": meta.get("case_name"),
                "year": meta.get("year"),
                "court": meta.get("court"),
                "holding": meta.get("holding"),
                "status": meta.get("status"),
                "text": results["documents"][0]
            }
        return None

    def get_all_cases(self) -> List[Dict]:
        results = self.collection.get(include=["metadatas"])
        cases = []
        if results and results.get("ids"):
            for i, case_id in enumerate(results["ids"]):
                meta = results["metadatas"][i]
                cases.append({
                    "case_id": case_id,
                    "case_name": meta.get("case_name"),
                    "year": meta.get("year"),
                    "court": meta.get("court"),
                    "holding": meta.get("holding"),
                    "status": meta.get("status"),
                    "filename": meta.get("filename", "")
                })
        return cases

    def get_citations(self, case_id: str) -> List[str]:
        results = self.edges_collection.get(where={"source": case_id})
        cited_cases = []
        if results and results.get("metadatas"):
            for meta in results["metadatas"]:
                if meta.get("type") == "CITES":
                    target = meta.get("target")
                    target_case = self.get_case(target)
                    if target_case:
                        cited_cases.append(target_case.get("case_name", target))
        return cited_cases

    def find_case_id_by_name(self, case_name: str) -> Optional[str]:
        target = self._normalize_case_name(case_name)
        if not target: return None
        results = self.collection.get(where={"normalized_name": target})
        if results and results.get("ids", []) and len(results["ids"]) > 0:
            return results["ids"][0]
        # Same fallback
        all_cases = self.get_all_cases()
        parts = target.split(' v ')
        if len(parts) == 2:
            p1_core = set(parts[0].split())
            p2_core = set(parts[1].split())
            if not p1_core or not p2_core: return None
            best_score = 0
            best_id = None
            for known in all_cases:
                k_name = self._normalize_case_name(known['case_name'])
                k_parts = k_name.split(' v ')
                if len(k_parts) == 2:
                    kp1_core = set(k_parts[0].split())
                    kp2_core = set(k_parts[1].split())
                    score_forward = len(p1_core.intersection(kp1_core)) + len(p2_core.intersection(kp2_core))
                    score_reverse = len(p1_core.intersection(kp2_core)) + len(p2_core.intersection(kp1_core))
                    max_score = max(score_forward, score_reverse)
                    if max_score > best_score and max_score >= 2:
                        best_score = max_score
                        best_id = known['case_id']
            if best_id: return best_id
        return None
