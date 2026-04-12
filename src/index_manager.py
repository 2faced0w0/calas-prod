import os
import csv
import logging

DATA_DIR = os.getenv("DATA_DIR", "D:\\context aware legal ai\\data")
INDEX_PATH = os.path.join(DATA_DIR, "kg_index.csv")

def load_index():
    index = {}
    if not os.path.exists(INDEX_PATH):
        return index
    try:
        with open(INDEX_PATH, mode='r', encoding='utf-8') as f:
            reader = csv.reader(f)
            lines = list(reader)
            if lines and lines[0] and lines[0][0] == "case_name":
                lines = lines[1:]  # skip header
            for row in lines:
                if len(row) >= 2:
                    case_name = row[0]
                    case_id = row[1]
                    index[case_name] = case_id
    except Exception as e:
        logging.error(f"Index load error: {e}")
    return index

def add_to_index(case_name, case_id):
    file_exists = os.path.exists(INDEX_PATH)
    try:
        with open(INDEX_PATH, mode='a', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(["case_name", "case_id"])
            writer.writerow([case_name, case_id])
    except Exception as e:
        logging.error(f"Index add error: {e}")

def remove_from_index(case_id):
    if not os.path.exists(INDEX_PATH): 
        return
    lines_to_keep = []
    header = None
    try:
        with open(INDEX_PATH, mode='r', encoding='utf-8') as f:
            reader = csv.reader(f)
            lines = list(reader)
            if lines and lines[0] and lines[0][0] == "case_name":
                header = lines[0]
                lines = lines[1:]
            for row in lines:
                if len(row) >= 2 and row[1] != case_id:
                    lines_to_keep.append(row)
                    
        with open(INDEX_PATH, mode='w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            if header:
                writer.writerow(header)
            writer.writerows(lines_to_keep)
    except Exception as e:
        logging.error(f"Index remove error: {e}")
