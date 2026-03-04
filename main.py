from fastapi import FastAPI
from embeddings import startup
from schema import DiscoverRequest, DiscoverResponse, Sequence
from embeddings import EmbeddingIndex
from transition_graph import setup_transition_graph
from sequence_generator import generate_sequence

app = FastAPI()
emb_index = EmbeddingIndex()

@app.post("/discover/", response_model=DiscoverResponse)
def discover_step(request: DiscoverRequest):
    results = startup(request.description, k=request.k, emb_index=emb_index)
    return DiscoverResponse(results=results)

@app.post('/transition/', response_model=DiscoverResponse)
def transition_step(request: DiscoverRequest):
    result = setup_transition_graph(emb_index, request.description)
    return DiscoverResponse(results=result)

@app.post('/sequence/', response_model=str)
def sequence_step(request: Sequence):
    result = generate_sequence(request.description, k=request.k, total_counts=request.total_counts)

    return "".join(result)