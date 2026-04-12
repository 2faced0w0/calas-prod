import os
import io
import uuid
import logging
from typing import List, Optional, Dict
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from contextlib import asynccontextmanager
from pypdf import PdfReader

from src.legal_kg import LegalKnowledgeGraph, CaseRecord
from src.retriever import RetrieverModule
from src.llm_engine import LLMInferenceEngine
from src.citation_verifier import CitationVerifier
from src.index_manager import add_to_index, remove_from_index
from src.missing_citations_manager import update_missing_for_case, resolve_new_case, remove_case_from_missing, load_missing


DATA_DIR = os.getenv("DATA_DIR", "D:\\context aware legal ai\\data")

@asynccontextmanager
async def lifespan(app: FastAPI):
    from populate_kg import populate_from_directory
    try:
        logging.info(f"Populating KG from {DATA_DIR}...")
        populate_from_directory(DATA_DIR, kg_instance=kg)
    except Exception as e:
        logging.warning(f"Startup warning: {e}")
    yield

app = FastAPI(title="CALAS API Server", lifespan=lifespan)

kg = LegalKnowledgeGraph()
retriever = RetrieverModule()
retriever.set_kg(kg)
llm = LLMInferenceEngine(model_name="phi3:instruct")
verifier = CitationVerifier(kg)

class GeneratePayload(BaseModel):
    query: str
    mode: str
    max_retries: int = 3

class CasePayload(BaseModel):
    case_name: str
    year: int
    court: str
    holding: str
    status: str
    cited_cases: List[str] = []

@app.get("/health")
def health_check():
    return {"status": "ok", "total_cases": len(kg.get_all_cases())}

@app.post("/generate")
def generate_argument(payload: GeneratePayload):
    context = retriever.assemble_context(payload.query, top_k=5)
    llm.set_context(context)
    
    all_cases = kg.get_all_cases()
    case_names = [c['case_name'] for c in all_cases]

    if payload.mode == "Standard LLM (Unsafe)":
        response_text = llm.generate_argument(payload.query)
        verification = verifier.verify_all_citations(response_text, attempt=1)
        audit = verifier.generate_audit_report(verification)
        audit["overall_valid"] = False
        return {
            "response_text": response_text,
            "audit_report": audit
        }
        
    elif payload.mode == "CALAS (Neuro-Symbolic)":
        retry_count = 0
        response_text = llm.generate_argument(payload.query, kg_case_names=case_names)
        verification = verifier.verify_all_citations(response_text, attempt=1)
        
        while not verification['overall_valid'] and retry_count < payload.max_retries:
            retry_count += 1
            bad_cases = [hc["citation"] for hc in verification["hallucinated_citations"]]
            feedback = (
                f"Your previous response FAILED validation because you hallucinated the following strictly prohibited cases: {bad_cases}. "
                f"You MUST completely rewrite your response to correct this! Remove entirely or replace those citations with strictly verified cases from the Context!"
            )
            response_text = llm.generate_argument(payload.query, kg_case_names=case_names, verification_feedback=feedback)
            verification = verifier.verify_all_citations(response_text, attempt=retry_count + 1)
            
        audit = verifier.generate_audit_report(verification)
        audit["overall_valid"] = verification["overall_valid"]
        
        if not audit["overall_valid"]:
            bad_cases = [hc["citation"] for hc in verification["hallucinated_citations"]]
            response_text = (
                f"**[CALAS SECURITY INTERVENTION]**\n\nThe underlying Generative Model attempted to hallucinate non-existent case law "
                f"({', '.join(bad_cases)}) and failed {payload.max_retries} neuro-symbolic correction cycles. "
                f"To maintain strict deterministic outputs and prevent data corruption, the generated output has been permanently quarantined and blocked.\n\n"
                f"*(Tip: Broaden the legal context or provide more precise parameters.)*"
            )
            
        return {
            "response_text": response_text,
            "audit_report": audit
        }
    else:
        raise HTTPException(status_code=400, detail="Invalid mode")

@app.post("/cases")
def add_case_manual(payload: CasePayload):
    case_id = f"C_{uuid.uuid4().hex[:8]}"
    record = CaseRecord(
        case_id=case_id,
        case_name=payload.case_name,
        year=payload.year,
        court=payload.court,
        holding=payload.holding,
        status=payload.status
    )
    kg.add_case(record)
    
    add_to_index(payload.case_name, case_id)
    
    unmapped = []
    for cited in payload.cited_cases:
        target_id = kg.find_case_id_by_name(cited)
        if target_id:
            kg.add_relationship(case_id, target_id)
        else:
            unmapped.append(cited)
            
    update_missing_for_case(case_id, unmapped)
    resolve_new_case(payload.case_name)
            
    return {"status": "ok", "case_id": case_id}

@app.post("/cases/upload")
async def upload_case_pdf(
    file: UploadFile = File(...),
    case_name: str = Form(...),
    year: int = Form(...),
    court: str = Form(...),
    holding: str = Form(None)
):
    try:
        content = await file.read()
        import os
        pdf_dir = os.path.join(DATA_DIR, "case_pdfs")
        if not os.path.exists(pdf_dir): os.makedirs(pdf_dir)
        with open(os.path.join(pdf_dir, f"{case_name}.pdf"), "wb") as f_out:
            f_out.write(content)
            
        reader = PdfReader(io.BytesIO(content))
        text = ""
        for page in reader.pages:
            t = page.extract_text()
            if t: text += str(t) + "\n"
            
        case_id = f"C_{uuid.uuid4().hex[:8]}"  # type: ignore
        
        # If Streamlit didn't pass the extracted holding, run the LLM fallback!
        if not holding or len(holding.strip()) < 10:
            engine = LLMInferenceEngine()
            meta = engine.extract_case_details(text)
            holding = meta.get("holding", text[:500] + "...")
            
        record = CaseRecord(
            case_id=case_id,
            case_name=case_name,
            year=year,
            court=court,
            holding=holding,
            status="VERIFIED",
            text=text,
            filename=f"{case_name}.pdf"
        )
        kg.add_case(record)
        
        add_to_index(case_name, case_id)
        
        citations = verifier.extract_case_citations(text)
        mapped = 0
        unmapped = []
        for cite in citations:
            target_id = kg.find_case_id_by_name(cite)
            if target_id and target_id != case_id:
                kg.add_relationship(case_id, target_id)
                mapped += 1
            elif not target_id:
                unmapped.append(cite)
                
        update_missing_for_case(case_id, unmapped)
        resolve_new_case(case_name)
                
        return {"status": "ok", "message": f"Extracted {len(citations)} citations, mapped {mapped}."}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/cases/extract_metadata")
async def extract_metadata(file: UploadFile = File(...)):
    try:
        content = await file.read()
        reader = PdfReader(io.BytesIO(content))
        text = ""
        for page in reader.pages:
            t = page.extract_text()
            if t: text += str(t) + "\n"
        
        # Inject deterministic LLM Parsing
        engine = LLMInferenceEngine()
        metadata = engine.extract_case_details(text)
        
        citations = verifier.extract_case_citations(text)
        
        return {
            "case_name": metadata.get("case_name", file.filename.replace(".pdf", "").strip() if file.filename else "Unknown Case"),
            "year": metadata.get("year", 2024),
            "court": metadata.get("court", "Unknown Court"),
            "citations": citations,
            "holding": metadata.get("holding", text[:500] + "...")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/kg/rebuild")
def rebuild_kg():
    from populate_kg import populate_from_directory
    try:
        added = populate_from_directory("D:\\context aware legal ai\\data", kg_instance=kg)
        
        all_cases = kg.get_all_cases()
        mapped = 0
        for case in all_cases:
            full = kg.get_case(case['case_id'])
            if full and full.get('text'):
                citations = verifier.extract_case_citations(full['text'])
                for cite in citations:
                    target_id = kg.find_case_id_by_name(cite)
                    if target_id and target_id != case['case_id']:
                        kg.add_relationship(case['case_id'], target_id)
                        mapped += 1

        return {"message": f"Graph refreshed. Added {added} new documents. Re-mapped {mapped} total citation edges.", "success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/cases/{case_id}")
def delete_case(case_id: str):
    try:
        # Delete root vector node
        kg.collection.delete(ids=[case_id])
        
        remove_from_index(case_id)
        
        remove_case_from_missing(case_id)
        
        # Sequentially clear forward and backward edges to avoid Chroma $or limits
        try: kg.edges_collection.delete(where={"source": case_id})
        except: pass
        try: kg.edges_collection.delete(where={"target": case_id})
        except: pass

        return {"message": "Case and topological edges cleanly excised.", "success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/cases/search")
def search_cases(query: str):
    try:
        # Check if query is explicitly an ID format
        if query.startswith("C_") or query.isdigit():
            results = kg.collection.get(ids=[query])
            if results and results.get("ids") and len(results["ids"]) > 0:
                case_id = results["ids"][0]
                meta = results["metadatas"][0]
                citations = kg.get_citations(case_id)
                return {
                    "case_id": case_id,
                    "case_name": meta.get("case_name"),
                    "year": meta.get("year"),
                    "court": meta.get("court"),
                    "holding": meta.get("holding"),
                    "filename": meta.get("filename"),
                    "citations": citations
                }
                
        # Secondary Check: Exact Title Match lookup
        predicted_id = kg.find_case_id_by_name(query)
        if predicted_id:
            results = kg.collection.get(ids=[predicted_id])
            if results and results.get("ids") and len(results["ids"]) > 0:
                case_id = results["ids"][0]
                meta = results["metadatas"][0]
                citations = kg.get_citations(case_id)
                return {
                    "case_id": case_id,
                    "case_name": meta.get("case_name"),
                    "year": meta.get("year"),
                    "court": meta.get("court"),
                    "holding": meta.get("holding"),
                    "filename": meta.get("filename"),
                    "citations": citations
                }
                
        # Tertiary Check: Keyword String Sub-Match lookup
        all_cases = kg.get_all_cases()
        sub_id = None
        for case in all_cases:
            if query.lower() in str(case.get("case_name", "")).lower():
                sub_id = case.get("case_id")
                break
                
        if sub_id:
            results = kg.collection.get(ids=[sub_id])
            if results and results.get("ids") and len(results["ids"]) > 0:
                case_id = results["ids"][0]
                meta = results["metadatas"][0]
                citations = kg.get_citations(case_id)
                return {
                    "case_id": case_id,
                    "case_name": meta.get("case_name"),
                    "year": meta.get("year"),
                    "court": meta.get("court"),
                    "holding": meta.get("holding"),
                    "filename": meta.get("filename"),
                    "citations": citations
                }
                
        return {"error": "No cases found"}
    except Exception as e:
        return {"error": str(e)}

@app.get("/kg/graph")
def get_graph_data():
    all_cases = kg.get_all_cases()
    nodes = []
    unique_names = set()
    valid_ids = set()
    
    for c in all_cases:
        cname = c.get('case_name', 'Unknown')
        if cname in unique_names:
            continue
            
        unique_names.add(cname)
        cid = c["case_id"]
        valid_ids.add(cid)
        
        # Tooltip with Case Name and ID only! Label empty to hide it from layout
        title_text = f"Case: {cname}\nID: {cid}"
        nodes.append({
            "id": cid, 
            "label": " ", 
            "title": title_text, 
            "case_name": cname, 
            "filename": c.get("filename"),
            "court": c.get("court"),
            "year": c.get("year"),
            "holding": c.get("holding")
        })
        
    edges = []
    
    results = kg.edges_collection.get()
    if results and results.get("metadatas"):
        for meta in results["metadatas"]:
            if meta["source"] in valid_ids and meta["target"] in valid_ids:
                edges.append({
                    "source": meta["source"],
                    "target": meta["target"],
                    "type": meta["type"]
                })
            
    return {"nodes": nodes, "edges": edges}

@app.get("/cases/{case_id}/missing")
def get_missing_citations(case_id: str):
    miss_map = load_missing()
    return {"missing_citations": miss_map.get(case_id, [])}

@app.get("/kg/stats")
def get_kg_stats():
    try:
        results = kg.edges_collection.get()
        present = len(results.get("ids", [])) if results else 0
    except:
        present = 0
        
    try:
        miss_map = load_missing()
        missing = sum(len(v) for v in miss_map.values())
    except:
        missing = 0
        
    tot = present + missing
    pct = int((present / tot) * 100) if tot > 0 else (100 if present > 0 else 0)
    return {"present_citations": present, "missing_citations": missing, "saturation": pct}
