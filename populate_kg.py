import os
import io
import csv
import sys
import uuid
from pypdf import PdfReader
from src.legal_kg import LegalKnowledgeGraph, CaseRecord
from src.citation_verifier import CitationVerifier

# Increase the CSV field size limit safely for large case judgements
max_int = sys.maxsize
while True:
    try:
        csv.field_size_limit(max_int)
        break
    except OverflowError:
        max_int = int(max_int / 10)

DATA_DIR_DEFAULT = os.getenv("DATA_DIR", "D:\\context aware legal ai\\data")

def populate_from_directory(data_dir=DATA_DIR_DEFAULT, kg_instance=None):
    kg = kg_instance or LegalKnowledgeGraph()
    verifier = CitationVerifier(kg)
    
    if not os.path.exists(data_dir):
        print(f"Directory {data_dir} not found.")
        return 0

    csv_path = os.path.join(data_dir, "cases_metadata.csv")
    pdf_dir = os.path.join(data_dir, "case_pdfs")
    
    added_count = 0
    pending_edges = []
    
    from src.index_manager import load_index, add_to_index
    kg_index = load_index()

    # 1. Faster Bulk Bulk-Ingestion via CSV
    if os.path.exists(csv_path):
        print("Parsing Master Metadata CSV...")
        try:
            # We must use proper encoding, frequently these massive text blobs are utf-8.
            with open(csv_path, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    case_id = row.get("case_id", "")
                    case_name = row.get("case_name", "").strip()
                    year_str = row.get("year", "2024")
                    court = row.get("court", "UNKNOWN")
                    holding = row.get("holding", "")
                    
                    try:
                        year = int(year_str)
                    except:
                        year = 2024
                        
                    if not case_name:
                        continue
                        
                    # Skip if already in index!
                    if case_name in kg_index:
                        continue
                        
                    # Slow vector lookup fallback
                    existing_id = kg.find_case_id_by_name(case_name)
                    if existing_id:
                        add_to_index(case_name, existing_id)
                        continue
                        
                    citations = verifier.extract_case_citations(holding)
                    
                    if not case_id:
                        case_id = f"C_{uuid.uuid4().hex[:8]}"
                        
                    record = CaseRecord(
                        case_id=case_id,
                        case_name=case_name,
                        year=year,
                        court=court,
                        holding=holding[:1000] + "..." if len(holding) > 1000 else holding,
                        status="VERIFIED",
                        text=holding
                    )
                    kg.add_case(record)
                    add_to_index(case_name, case_id)
                    
                    # Store citations to map edges in pass 2
                    for cite in citations:
                        pending_edges.append((case_id, cite))
                            
                    added_count += 1
                    print(f"Ingested via CSV: {case_name}")
        except Exception as e:
            print(f"Error parsing CSV: {e}")

    # 2. Fallback / PDF parsing for remaining files
    if os.path.exists(pdf_dir):
        print("Scanning case_pdfs for unmapped judgements...")
        for filename in os.listdir(pdf_dir):
            if filename.lower().endswith(".pdf"):
                case_name = filename[:-4].strip()
                
                # Check flat-file cache array instantaneously
                if case_name in kg_index:
                    continue
                
                existing_id = kg.find_case_id_by_name(case_name)
                if existing_id:
                    add_to_index(case_name, existing_id)
                    continue
                    
                path = os.path.join(pdf_dir, filename)
                try:
                    text = ""
                    reader = PdfReader(path)
                    for page in reader.pages:
                        t = page.extract_text()
                        if t: text += str(t) + "\n"
                        
                    citations = verifier.extract_case_citations(text)
                    
                    # LLM Generation per file!
                    from src.llm_engine import LLMInferenceEngine
                    engine = LLMInferenceEngine()
                    meta = engine.extract_case_details(text)
                    
                    case_id = f"C_{uuid.uuid4().hex[:8]}"
                    record = CaseRecord(
                        case_id=case_id,
                        case_name=meta.get("case_name", case_name)[:100],
                        year=meta.get("year", 2024),
                        court=meta.get("court", "Unknown Court")[:100],
                        holding=meta.get("holding", text[:500]),
                        status="VERIFIED",
                        text=text,
                        filename=filename
                    )
                    kg.add_case(record)
                    add_to_index(case_name, case_id)
                    
                    for cite in citations:
                        pending_edges.append((case_id, cite))
                            
                    added_count += 1
                    print(f"Ingested via PDF: {case_name}")
                except Exception as e:
                    print(f"Failed to process {filename}: {e}")

    # Pass 2: Resolve all edges now that nodes are populated
    if pending_edges:
        print(f"\nPass 2: Resolving {len(pending_edges)} citation edges...")
        mapped_edges = 0
        from src.missing_citations_manager import load_missing, save_missing, resolve_new_case
        miss_data = load_missing()
        
        for source_id, cite_name in pending_edges:
            target_id = kg.find_case_id_by_name(cite_name)
            if target_id and target_id != source_id:
                kg.add_relationship(source_id, target_id)
                mapped_edges += 1
            elif not target_id:
                if source_id not in miss_data:
                    miss_data[source_id] = []
                if cite_name not in miss_data[source_id]:
                    miss_data[source_id].append(cite_name)
                    
        # Flush the full state instantaneously back back to disk
        save_missing(miss_data)
        print(f"Successfully mapped {mapped_edges} citation edges!")

    return added_count

if __name__ == "__main__":
    added = populate_from_directory()
    print(f"\nPopulation complete. Total new cases added: {added}")