from pydantic import BaseModel

class DiscoverRequest(BaseModel):
    description: str
    k: int = 3
    

class DiscoverResponse(BaseModel):
    results: list

class Sequence(BaseModel):
    description: str
    k: int
    total_counts: int
