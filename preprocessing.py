import json
from typing import Any, Dict, List
import nltk
import re
from dict_file import REL_PATTERNS_RAW, groups
from utils import normalize_term

def grouping():
    with open("./samples/combined_ballet_dictionary.json", "r", encoding="utf-8") as f:
        data = json.load(f)
        for term, definition in data.items():
            data[term] = {"definition": definition, "group": []}

            for group_name, keywords in groups.items():
                # Check if any keyword for this group is in the definition
                if any(keyword in data[term]["definition"].lower() for keyword in keywords):
                    data[term]["group"].append(group_name)
    

    with open("./samples/combined_ballet_dictionary_v2.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def tokenize():
    with open("./samples/combined_ballet_dictionary_v2.json", "r", encoding="utf-8") as f:
        data = json.load(f)
        end_dict = []
        for k, v in data.items():
            new_dict = {}
            new_dict["term"] = k
            new_dict["normalized"] = normalize_term(k)
            new_dict["definition"] = v['definition']
            new_dict["groups"] = v['group']
            new_dict["tokens"] = nltk.word_tokenize(k)
            new_dict["relationships"] = []
            new_dict["embedding"] = None

            end_dict.append(new_dict)
    with open("./samples/combined_ballet_dictionary_v3.json", "w", encoding="utf-8") as f:
        json.dump(end_dict, f, indent=4, ensure_ascii=False)


REL_PATTERNS = [
    (re.compile(pat, flags=re.IGNORECASE | re.UNICODE), rel_type, has_targets)
    for (pat, rel_type, has_targets) in REL_PATTERNS_RAW
]

# ---------- helpers ----------
def normalize_term_token(s: str) -> str:
    """Normalize a captured target term (e.g., 'glissade', 'fifth position')."""
    s = normalize_term(s)
    # strip trailing generic words if alone
    s = re.sub(r"\b(position|step|movement|pose)\b$", "", s).strip()
    # strip trivial punctuation
    s = s.strip(".,;:!?'\"-–—")
    return s

SPLIT_RE = re.compile(r"\s*(?:,|/|;|(?:\s+and\s+)|(?:\s+or\s+)|(?:\s*&\s*))\s*")

def split_targets(raw: str) -> List[str]:
    parts = [p for p in SPLIT_RE.split(raw) if p]
    return [normalize_term_token(p) for p in parts if p]

# Set of very generic tokens we typically want to ignore as targets
GENERIC_TARGETS = {"movement", "position", "step", "pose", "action"}

def add_unique(rels: List[Dict[str, Any]], item: Dict[str, Any], seen: set):
    key = tuple(sorted(item.items()))
    if key not in seen:
        rels.append(item)
        seen.add(key)

# ---------- extractor ----------

def extract_relationships_file(in_path: str, out_path: str) -> None:
    with open(in_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for entry in data:
        text = entry.get("definition", "") or ""
        text_norm = normalize_term(text)

        # Start from any existing relationships to avoid clobbering prior runs
        rels: List[Dict[str, Any]] = list(entry.get("relationships", []))
        seen = set(tuple(sorted(r.items())) for r in rels)

        for cregex, rel_type, has_targets in REL_PATTERNS:
            for m in cregex.finditer(text_norm):

                if has_targets:
                    if m.lastindex and m.lastindex >= 1:
                        raw = m.group(1)
                        for tgt in split_targets(raw):
                            if not tgt or tgt in GENERIC_TARGETS:
                                continue
                            add_unique(rels, {"type": rel_type, "target": tgt}, seen)
                else:
                    # patterns with captured value
                    if m.lastindex and m.lastindex >= 1:
                        val = normalize_term_token(m.group(1))
                        add_unique(rels, {"type": rel_type, "value": val or None}, seen)
                    else:
                        # fixed tag (no group)
                        add_unique(rels, {"type": rel_type, "value": None}, seen)

        entry["relationships"] = rels

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        
#grouping()
#tokenize()
#extract_relationships_file('samples/combined_ballet_dictionary_v3.json', 'samples/combined_ballet_dictionary_v4.json')

def adding_relationships():
    data_loader = json.load(open("./samples/combined_ballet_dictionary_v4.json", "r", encoding="utf-8"))
    
    arms_def = ['port de bras', 'bras', 'arm', 'en bas', 'en avant', 'en couronne', 'en haut', 'en seconde']
    feet_def = ['foot', 'en croix', 'stretched', 'point', 'demi-pointe', 'flat', 'flexed', 'tendu', 'dégagé', 'glissé']
    intensity = ['jump','beat','fast', 'big', 'strong', 'sharp', 'sudden', 'hard', 'strike', 'hit', 'powerful', 'forceful', 'explosive']
    rhythmic = ['fast', 'rythmic', 'sudden', 'sharp', 'grand']
    repeat = ['repeat', 'again', 'repeated', 'repeating', 'continue', 'keep', 'hold', 'sustain', 'maintain']
    movement = ['movement', 'step', 'pose', 'jump', 'turn', 'leap', 'slide', 'glide', 'transfer', 'shift', 'travel', 'traveling', 'action', 'to']
    pose = ['pose', 'position', 'placement', 'alignment', 'posture', 'slow', 'stationary', 'still','static']
    for data in data_loader:
        if any(arm in data['definition'].lower() for arm in arms_def) or any(pos in data['definition'].lower() for pos in pose):
            if any(inten in data['definition'].lower() for inten in intensity):
                data['arms_intensity'] = 2
            else:
                data['arms_intensity'] = 1
        else:
            data['arms_intensity'] = 0

        if any(ft in data['definition'].lower() for ft in feet_def) or any(mov in data['definition'].lower() for mov in movement):
            if any(inten in data['definition'].lower() for inten in intensity):
                data['feet_intensity'] = 2
            else:
                data['feet_intensity'] = 1
        else:
            data['feet_intensity'] = 0
        

        if any(rhythm in data['definition'].lower() for rhythm in rhythmic):
            data['rhythmic'] = 1
        else:
            data['rhythmic'] = 0

        if any(rep in data['definition'].lower() for rep in repeat):
            data['repeat'] = True
        else:
            data['repeat'] = False

        data['counts'] = infer_counts(data['definition'])

    json.dump(data_loader, open("./samples/combined_ballet_dictionary_v5.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)


def infer_counts(text):
    t = text.lower()
    if "adage" in t or "sustained" in t:
        return 4
    if "slow" in t:
        return 2
    if "double" in t:
        return 4
    if "turn" in t:
        return 2
    if "hold" in t or "pose" in t:
        return 2
    return 1

adding_relationships()