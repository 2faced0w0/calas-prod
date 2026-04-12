import os
import shutil
import sys

def main():
    print("Initiating CALAS Storage Synchronization Sequence...")
    
    DATA_DIR = os.getenv("DATA_DIR", r"D:\context aware legal ai\data")
    chroma_path = os.path.join(DATA_DIR, "chroma_kg")
    
    if os.path.exists(chroma_path):
        print(f"Purging outdated database: {chroma_path}")
        shutil.rmtree(chroma_path)
        
    index_path = os.path.join(DATA_DIR, "kg_index.csv")
    if os.path.exists(index_path):
        print("Purging flat-file index cache")
        os.remove(index_path)
        
    missing_path = os.path.join(DATA_DIR, "missing_citations.json")
    if os.path.exists(missing_path):
        print("Purging legacy mapping pool")
        os.remove(missing_path)

    # Assuming code resides relative to python invocation
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from populate_kg import populate_from_directory
    
    print("\nTriggering intelligent PDF parsing sweep...")
    print("Repopulating fresh KG from documents...")
    added = populate_from_directory(DATA_DIR)
    print(f"\n[SUCCESS] Extracted and re-mapped {added} precise case graphs safely.")

if __name__ == "__main__":
    main()
