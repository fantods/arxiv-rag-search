# arXiv RAG Search

A Retrieval-Augmented Generation (RAG) application built on top of the [arXiv Dataset](https://www.kaggle.com/datasets/Cornell-University/arxiv) to enable semantic search and question-answering over academic papers.

## Architecture

- **Frontend**: React SPA with Vite
- **Backend**: FastAPI (Python)
- **Database**: SQLite for paper metadata
- **Vector Database**: ChromaDB for embeddings
- **Embeddings**: sentence-transformers (all-MiniLM-L6-v2)
- **LLM**: Ollama (local inference)

## Prerequisites

Before you begin, ensure you have the following installed:

1. **Python 3.11+**
   ```bash
   python --version
   ```

2. **uv** (Python package manager)
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. **Node.js 18+ and npm**
   ```bash
   node --version
   npm --version
   ```

4. **Ollama** (for local LLM inference)
   ```bash
   # macOS
   brew install ollama
   
   # Linux
   curl -fsSL https://ollama.com/install.sh | sh
   ```

5. **Kaggle API** (optional, for downloading the dataset)
   ```bash
   pip install kaggle
   ```
   
   You'll need to set up Kaggle API credentials:
   - Go to https://www.kaggle.com/settings
   - Scroll to "API" section and click "Create New API Token"
   - This downloads `kaggle.json` - place it in `~/.kaggle/`
   ```bash
   mkdir -p ~/.kaggle
   mv ~/Downloads/kaggle.json ~/.kaggle/
   chmod 600 ~/.kaggle/kaggle.json
   ```

## Step 1: Download the arXiv Dataset

The arXiv dataset contains metadata for ~2.4 million academic papers.

### Option A: Using Kaggle API (Recommended)

```bash
# Download the dataset
kaggle datasets download -d Cornell-University/arxiv -p ~/Downloads

# Unzip it
unzip ~/Downloads/arxiv.zip -d ~/Downloads/arxiv-data

# Move to project root
mv ~/Downloads/arxiv-data/arxiv-metadata-oai-snapshot.json .
```

### Option B: Direct Download

1. Go to https://www.kaggle.com/datasets/Cornell-University/arxiv
2. Click "Download" (requires Kaggle account)
3. Unzip and move `arxiv-metadata-oai-snapshot.json` to the project root

## Step 2: Import Papers into SQLite

Convert the JSON dataset into a SQLite database for efficient querying.

```bash
# From the project root
uv run scripts/import_json_to_sqlite.py arxiv-metadata-oai-snapshot.json

# This creates arxiv.db (~4.5GB) with ~2.4 million papers
```

**Options:**
- `--db <path>`: Specify custom database path (default: `arxiv.db`)
- `--batch-size <n>`: Insert batch size (default: 1000)
- `--reset`: Delete existing database before import

```bash
# Example: Reset and import with larger batch size
uv run scripts/import_json_to_sqlite.py arxiv-metadata-oai-snapshot.json --reset --batch-size 5000
```

## Step 3: Set Up Ollama

Install and configure Ollama for local LLM inference.

```bash
# Start Ollama server (runs in background)
ollama serve

# In a new terminal, pull the model
ollama pull llama3.2

# Verify it's working
ollama run llama3.2 "Hello, how are you?"
```

**Alternative models:**
```bash
ollama pull llama3.1        # Larger, more capable
ollama pull mistral         # Fast and efficient
ollama pull phi3            # Small and fast
```

## Step 4: Generate Embeddings

Create vector embeddings for all papers and store them in ChromaDB.

```bash
# From the project root, embed all papers
uv run scripts/embed_to_chroma.py

# For testing, start with a subset
uv run scripts/embed_to_chroma.py --limit 10000
```

**Options:**
- `--db <path>`: SQLite database path (default: `arxiv.db`)
- `--chroma <path>`: ChromaDB storage path (default: `chroma_db`)
- `--batch-size <n>`: Embedding batch size (default: 100)
- `--limit <n>`: Limit number of papers to embed (default: all)

```bash
# Example: Custom paths and batch size
uv run scripts/embed_to_chroma.py --db arxiv.db --chroma chroma_db --batch-size 200 --limit 50000
```

**Note:** Embedding all ~2.4M papers takes several hours. Start with `--limit 10000` to test the system.

## Step 5: Configure Environment Variables (Optional)

Create a `.env` file in the `app/` directory:

```bash
cp app/.env.example app/.env
```

Edit `app/.env`:
```env
CHROMA_PATH=chroma_db
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

## Step 6: Install Backend Dependencies

```bash
cd app

# Create virtual environment and install dependencies
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
uv pip install -r requirements.txt
```

Or simply run with uv (auto-creates venv):
```bash
cd app
uv run uvicorn main:app --reload
```

## Step 7: Install Frontend Dependencies

```bash
cd frontend
npm install
```

## Step 8: Run the Application

### Terminal 1: Ollama Server
```bash
ollama serve
```

### Terminal 2: Backend API
```bash
cd app
uv run uvicorn main:app --reload --port 8000
```

The API will be available at http://localhost:8000

### Terminal 3: Frontend Dev Server
```bash
cd frontend
npm run dev
```

The frontend will be available at http://localhost:5173

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check with ChromaDB stats |
| `/search` | POST | RAG search query |
| `/debug/sample` | GET | Sample papers from ChromaDB |

### Search Request

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the latest advances in transformer architectures?", "limit": 5}'
```

### Response Format

```json
{
  "query": "What are the latest advances in transformer architectures?",
  "answer": "Based on the papers found...",
  "sources": [
    {
      "id": "2301.12345",
      "title": "Paper Title",
      "abstract": "Paper abstract...",
      "authors": "Author Names",
      "categories": "cs.LG, cs.AI",
      "distance": 0.234,
      "url": "https://arxiv.org/abs/2301.12345"
    }
  ]
}
```

## Project Structure

```
arxiv-rag-search/
├── app/
│   ├── main.py              # FastAPI application
│   ├── requirements.txt     # Python dependencies
│   ├── .env.example         # Environment template
│   └── .venv/               # Virtual environment
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # Main React component
│   │   └── App.css          # Styles
│   ├── package.json
│   └── vite.config.js
├── scripts/
│   ├── import_json_to_sqlite.py  # Import JSON to SQLite
│   └── embed_to_chroma.py        # Generate embeddings
├── arxiv.db                 # SQLite database (gitignored)
├── chroma_db/               # Vector embeddings (gitignored)
├── .gitignore
└── README.md
```

## Troubleshooting

### "No such table: papers"
The SQLite database wasn't created or is in the wrong location. Run from project root:
```bash
uv run scripts/import_json_to_sqlite.py arxiv-metadata-oai-snapshot.json --reset
```

### "No relevant papers found"
ChromaDB is empty or embeddings weren't generated. Check:
```bash
curl http://localhost:8000/
# Should show count > 0

# If count is 0, re-run embedding
uv run scripts/embed_to_chroma.py --limit 10000
```

### Ollama Connection Errors
```bash
# Ensure Ollama is running
ollama serve

# Check model is installed
ollama list

# Pull model if missing
ollama pull llama3.2
```

### Frontend Can't Connect to Backend
The Vite dev server proxies `/search` to the backend. Ensure:
1. Backend is running on port 8000
2. Frontend is accessing via the Vite dev server (port 5173)

### Slow Embedding Generation
Embedding 2.4M papers takes time. Options:
- Use `--limit` to embed a subset first
- Increase `--batch-size` for faster processing
- Ensure you have sufficient RAM (8GB+ recommended)

## Development

### Run Backend Tests
```bash
cd app
uv run pytest
```

### Lint Backend
```bash
cd app
uv run ruff check .
```

### Build Frontend for Production
```bash
cd frontend
npm run build
```

## License

MIT
