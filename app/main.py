from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class SearchQuery(BaseModel):
    query: str
    limit: int = 10


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/items/{item_id}")
def read_item(item_id: int):
    return {"item_id": item_id}


@app.post("/search")
def search(search_query: SearchQuery):
    return {"query": search_query.query, "results": []}
