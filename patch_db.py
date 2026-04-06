import os
import shutil
import sys

def main():
    print("Initiating CALAS Storage Synchronization Sequence...")
    
    # 1. Clean ChromaDB 
    chroma_path = r"D:\context aware legal ai\data\chroma_kg"
    if os.path.exists(chroma_path):
        print(f"Purging outdated database: {chroma_path}")
        shutil.rmtree(chroma_path)
        
    # 2. Clean caching index
    index_path = r"D:\context aware legal ai\data\kg_index.csv"
    if os.path.exists(index_path):
        print("Purging flat-file index cache")
        os.remove(index_path)
        
    # 3. Clean missing map
    missing_path = r"D:\context aware legal ai\data\missing_citations.json"
    if os.path.exists(missing_path):
        print("Purging legacy mapping pool")
        os.remove(missing_path)

    # 4. Trigger Repopulation
    sys.path.append(r"D:\context aware legal ai\calas")
    
    print("\nTriggering intelligent PDF parsing sweep...")
    from populate_kg import populate_from_directory
    added = populate_from_directory(r"D:\context aware legal ai\data")
    print(f"\n[SUCCESS] Extracted and re-mapped {added} precise case graphs safely.")

if __name__ == "__main__":
    main()
