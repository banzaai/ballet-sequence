import json
import random
from transition_graph import recommend_next
from embeddings import EmbeddingIndex

def generate_sequence(prompt, k=100, total_counts=8, beam_width=5, emb_index=None, repeat_penalty: float = 3.5):
    # Load step dictionary (term -> step data)
    with open("./samples/combined_ballet_dictionary_v5.json", "r", encoding="utf-8") as f:
        data_loader = json.load(f)
        data_loader = {entry["normalized"]: entry for entry in data_loader}
        
    remaining_counts = total_counts

    # allow caller to pass a pre-built EmbeddingIndex; create one as a fallback
    if emb_index is None:
        emb_index = EmbeddingIndex()

    start_word = emb_index.search_by_text(prompt.strip().lower())
    dance_move = start_word[0][2]
    remaining_counts -= dance_move.get("counts", 0)
    prep_step = "Starting off with " + get_transition('preparation', emb_index) + " continuing with "
    result = [prep_step, dance_move['normalized']]

    while remaining_counts > 0:
        # Get recommendations for the next step
        recommendations = recommend_next(emb_index, dance_move['normalized'], k=k)

        # Apply repeat penalty to already used steps
        scored_recommendations = []
        for rec in recommendations:
            score = rec['score']
            if rec['term'] in data_loader:
                step_counts = data_loader[rec['term']].get("counts", 0)
                if step_counts > 0:
                    score /= (repeat_penalty ** step_counts)  # Penalize based on how many times it's been used
            scored_recommendations.append((rec['term'], score))

        # Sort by adjusted score and select top candidates
        scored_recommendations.sort(key=lambda x: x[1], reverse=True)
        top_candidates = scored_recommendations[:beam_width]
        
        if not top_candidates:
            break
        
        # Randomly select the next step from the top candidates
        next_step_id = random.choices(
            [candidate[0] for candidate in top_candidates],
            weights=[candidate[1] for candidate in top_candidates],
            k=1
        )[0]
        
        next_step = data_loader[next_step_id]
        remaining_counts -= next_step.get("counts", 0)
        
        # Update start_word for the next iteration
        start_word = next_step_id
        result.append(start_word)

        add_transition = " and then: " + get_transition('transition', emb_index) + " "
        result.append(add_transition)

    if not start_word:
        raise ValueError(f"No matching step found for prompt: '{prompt}'")

    result.append(" and to finish: " + get_transition('ending', emb_index))
    return result

def get_transition(step, emb_index):
    list_trans = emb_index.search_by_text(step.strip().lower())
    return random.choice(list_trans)[0] if list_trans else None
