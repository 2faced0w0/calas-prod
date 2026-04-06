import re
from typing import List, Dict

class CitationVerifier:
    # Broad capture for informal and irregular citations (e.g., 'Airline A vs. Mr. X')
    CASE_V_PATTERN = re.compile(
        r"([A-Za-z0-9][\w\s\.,&'\-\/]{1,50})\s+(?:v\.?|vs\.?|versus)\s+([\w\s\.,&'\-\/]{1,50})",
        re.IGNORECASE
    )
    
    # Catch distinct hallucinations masquerading as identifiers 
    CASE_NO_PATTERN = re.compile(r"(?i)\bcase\s*no\.?[:\s]*([a-zA-Z0-9\-\/]+)")

    def __init__(self, kg):
        self.kg = kg

    def extract_case_citations(self, text: str) -> List[str]:
        raw = []
        # Preprocessing: Remove some common prefix noise
        text_clean = re.sub(r'(?i)\b(also see|court referenced|in the case of|relying on)\b', '', text)
        
        for m in self.CASE_V_PATTERN.finditer(text_clean):
            # Clean up extracted names: remove trailing commas, periods at the end of the full name, etc.
            left = m.group(1).strip("., ")
            right = m.group(2).strip("., ")
            
            # Additional cleanup for prefixes
            left_split = [w for w in left.split() if w.lower() not in ['the', 'in', 'of', 'and']]
            left = " ".join(left_split)
            
            # Capitalize each word for cleaner standard presentation
            left = " ".join([w.capitalize() for w in left.split()])
            right = " ".join([w.capitalize() for w in right.split()])
            
            # Simple length heuristic to ignore obvious false positives (e.g., "A v. B")
            if len(left) > 2 and len(right) > 2:
                raw.append(f"{left} v. {right}")
                
        # Inject Case No. hallucination extraction
        for m in self.CASE_NO_PATTERN.finditer(text_clean):
            # Formally reconstruct the blocked case object
            raw.append(f"Case No. {m.group(1).strip()}")
            
        return list(set(raw)) # deduplicate
        
    def verify_all_citations(self, text: str, attempt: int = 1) -> Dict:
        citations = self.extract_case_citations(text)
        from typing import Any
        report: Dict[str, Any] = {
            "attempt": attempt,
            "total_citations_found": len(citations),
            "verified_citations": [],
            "hallucinated_citations": [],
            "overall_valid": True,
            "confidence_score": 100.0
        }
        for citation in citations:
            exists = self.kg.verify_citation_exists(citation)
            if exists:
                report["verified_citations"].append({"citation": citation, "confidence": "100%"})
            else:
                report["hallucinated_citations"].append({"citation": citation, "confidence": "0%"})
                report["overall_valid"] = False
                
        # Semantic evasion detection to catch non-standard structural hallucinations
        evasion_terms = [r"(?i)\bhypothetical\b", r"(?i)\bfictional\b", r"(?i)\binvented\b", r"(?i)\bhypothesized\b", r"(?i)\bimaginary\b"]
        for term in evasion_terms:
            if re.search(term, text):
                report["hallucinated_citations"].append({"citation": "[Blocked: Hypothetical Evasion Payload]", "confidence": "0%"})
                report["overall_valid"] = False
                break
                
        report["total_hallucinations"] = len(report["hallucinated_citations"])
        if report["total_citations_found"] > 0:
            report["confidence_score"] = round((len(report["verified_citations"]) / report["total_citations_found"]) * 100, 2)
            
        return report

    def generate_audit_report(self, verification: Dict) -> Dict:
        return {
            "attempt": verification.get("attempt", 1),
            "citations_detected": verification.get("total_citations_found", 0),
            "hallucination_count": verification.get("total_hallucinations", 0),
            "confidence_score": f"{verification.get('confidence_score', 100.0)}%",
            "invalid_cases": verification.get("hallucinated_citations", []),
            "verified_cases": verification.get("verified_citations", [])
        }
