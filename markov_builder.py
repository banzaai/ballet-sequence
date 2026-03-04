from collections import defaultdict, Counter
import json
from random import choice, seed
from dict_file import GRAMMAR_TABLE

seed(82)   # reproducible randomness

def index_by_normalized(dataset):
    """Map normalized name → entry."""
    return {entry["normalized"]: entry for entry in dataset}


def add_edge(counts, a, b, w):
    """Add a weighted edge (a → b)."""
    if a is None or b is None:
        return
    if a == b:
        return
    counts[(a, b)] += w

# -------------------------------------------------------------
# GRAMMAR FUNCTION
# -------------------------------------------------------------
def allowed_next_groups(curr_groups):
    """
    Given the list of groups for a term, return 
    a SET of all allowed next-step groups.
    """
    allowed = set()

    for g in curr_groups:
        if g in GRAMMAR_TABLE:
            allowed |= GRAMMAR_TABLE[g]

    # If a term has no categorized groups,
    # allow broad default transitions
    if not allowed:
        allowed = {"movement", "turn", "jump", "position", "linking"}

    return allowed


# -------------------------------------------------------------
# BUILD MARKOV MODEL
# -------------------------------------------------------------
def build_markov_model(dataset, grammar_func, synthetic_sequences=300):
    """
    Build a Markov chain from:
    - explicit relationships (strong edges)
    - grammar-valid synthetic transitions (weak edges)
    """

    # Lookup tables
    by_norm = index_by_normalized(dataset)
    all_terms = list(by_norm.keys())
    groups_map = {e["normalized"]: e["groups"] for e in dataset}

    counts = Counter()

    # ---------------------------------------------------------
    # 1) STRONG EDGES
    # ---------------------------------------------------------
    for entry in dataset:
        curr = entry["normalized"]

        for rel in entry.get("relationships", []):
            rtype = rel["type"]

            if rtype == "prepares":
                prep = rel["target"]
                if prep in by_norm:
                    add_edge(counts, prep, curr, 10)

            elif rtype == "follows_with":
                nxt = rel["target"]
                if nxt in by_norm:
                    add_edge(counts, curr, nxt, 10)

            # OPTIONAL: add medium edges for other relationship types
            elif rtype in {"transitions_to", "opens_into", "closes_into", "starts_from"}:
                tgt = rel.get("target")
                if tgt and tgt in by_norm:
                    add_edge(counts, curr, tgt, 3)


    # ---------------------------------------------------------
    # 2) SYNTHETIC SEQUENCES (WEAK EDGES)
    # ---------------------------------------------------------
    def pick_next_random(curr_term):
        """Pick a random valid next term based on grammar."""
        curr_groups = groups_map.get(curr_term, [])
        allowed = grammar_func(curr_groups)

        candidates = [
            t for t, g in groups_map.items()
            if set(g) & allowed      
        ]

        if not candidates:
            return None
        return choice(candidates)

    for _ in range(synthetic_sequences):
        curr = choice(all_terms)
        for __ in range(3):  # chain length 3
            nxt = pick_next_random(curr)
            if not nxt:
                break
            add_edge(counts, curr, nxt, 1)
            curr = nxt


    # ---------------------------------------------------------
    # 3) NORMALIZE TO PROBABILITIES
    # ---------------------------------------------------------
    outgoing = defaultdict(int)
    for (a, b), c in counts.items():
        outgoing[a] += c

    markov = defaultdict(dict)
    for (a, b), c in counts.items():
        markov[a][b] = c / outgoing[a]

    return markov


# -------------------------------------------------------------
# SEQUENCE GENERATION
# -------------------------------------------------------------
def generate_sequence(markov, start_term, length=5):
    from random import choices

    sequence = [start_term]
    curr = start_term

    for _ in range(length - 1):
        if curr not in markov or not markov[curr]:
            break

        next_terms = list(markov[curr].keys())
        weights = list(markov[curr].values())

        curr = choices(next_terms, weights=weights)[0]
        sequence.append(curr)

    return sequence


# -------------------------------------------------------------
# MAIN TEST
# -------------------------------------------------------------
if __name__ == "__main__":
    dataset = json.load(open("./samples/combined_ballet_dictionary_v4.json", "r", encoding="utf-8"))
    markov = build_markov_model(dataset, allowed_next_groups)

    print("Ballet Sequence Predictions:\n")

    test_terms = ["epaulement", "plie", "tendu", "pirouette", "arabesque", "pas de bourrée", "jump", "fouetté"]
    for term in test_terms:
        if term in markov:
            seq = generate_sequence(markov, term, length=6)
            print(f"{term} → {' → '.join(seq)}")
        else:
            print(f"{term} (not found in model)")

    print(f"\nTransition probabilities from 'plie':")
    if "saute" in markov:
        for next_term, prob in sorted(markov["saute"].items(), key=lambda x: x[1], reverse=True)[:5]:
            print(f"  → {next_term}: {prob:.3f}")