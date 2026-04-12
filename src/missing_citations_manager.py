import os
import json
import logging

DATA_DIR = os.getenv("DATA_DIR", "D:\\context aware legal ai\\data")
MISSING_PATH = os.path.join(DATA_DIR, "missing_citations.json")

def load_missing() -> dict:
    if not os.path.exists(MISSING_PATH):
        return {}
    try:
        with open(MISSING_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f"Missing Citations load error: {e}")
        return {}

def save_missing(data: dict):
    os.makedirs(os.path.dirname(MISSING_PATH), exist_ok=True)
    try:
        with open(MISSING_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        logging.error(f"Missing Citations save error: {e}")

def update_missing_for_case(case_id: str, missing_cites: list):
    data = load_missing()
    if missing_cites:
        data[case_id] = missing_cites
    elif case_id in data:
        del data[case_id]
    save_missing(data)

def remove_case_from_missing(case_id: str):
    data = load_missing()
    if case_id in data:
        del data[case_id]
        save_missing(data)

def resolve_new_case(case_name: str):
    data = load_missing()
    modified = False
    
    # Check if the new case_name exists in any missing lists and cure it
    for cid, missing_list in list(data.items()):
        if case_name in missing_list:
            missing_list.remove(case_name)
            modified = True
            if not missing_list:
                del data[cid]
                
    if modified:
        save_missing(data)
