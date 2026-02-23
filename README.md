# arXiv RAG Search

My idea here is to create a RAG (retrieval augmented generation) on top of the [arXiv Dataset](https://www.kaggle.com/datasets/Cornell-University/arxiv) to allow for easy searching of relevant articles to find recent research.


You can fetch the dataset with this command: 


```
#!/bin/bash
curl -L -o ~/Downloads/arxiv.zip\
  https://www.kaggle.com/api/v1/datasets/download/Cornell-University/arxiv
```


We fetch the embedding model and language model here with ollama

```
ollama pull hf.co/CompendiumLabs/bge-base-en-v1.5-gguf
ollama pull hf.co/bartowski/Llama-3.2-1B-Instruct-GGUF

```


## Components

- React frontend to search
- Store all the articles in SQLite for portability
- Embeddings stored inside a vector DB
- FastAPI backend
- Everything running on Docker



## Backend

`cd app && uv run uvicorn main:app --reload`


## Frontend

`cd frontend && npm run dev`
```
