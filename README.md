# Local LLM-Powered PDF QA API

A production-ready FastAPI backend service that allows users to upload PDF documents, query their content, and receive AI-generated answers using a **local LLM** (no external API dependencies).

## 🌟 Features

- **PDF Upload & Processing**: Extract text from PDFs with intelligent chunking
- **Local LLM Integration**: Uses Ollama for completely local inference (llama2, mistral, phi, etc.)
- **Vector Search**: ChromaDB-powered semantic search for relevant context retrieval
- **Smart Caching**: Avoids re-embedding already processed documents
- **FastAPI Backend**: Async endpoints with automatic API documentation
- **Type Safety**: Full typing with Pydantic models
- **Docker Support**: Easy deployment with Docker and docker-compose
- **Health Monitoring**: Built-in health check endpoint

## 🏗️ Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────────┐
│          FastAPI Application            │
│  ┌───────────┐  ┌──────────┐  ┌──────┐ │
│  │  /upload  │  │  /query  │  │/health│ │
│  └─────┬─────┘  └────┬─────┘  └──────┘ │
└────────┼─────────────┼──────────────────┘
         │             │
    ┌────▼────┐   ┌────▼────┐
    │   PDF   │   │ Vector  │
    │ Service │   │  Store  │
    └────┬────┘   └────┬────┘
         │             │
         │        ┌────▼────────┐
         │        │  ChromaDB   │
         │        │ (Embeddings)│
         │        └─────────────┘
         │
    ┌────▼─────────────┐
    │   LLM Service    │
    │   (Ollama)       │
    └──────────────────┘
```

## 📋 Requirements

- **Python**: 3.10 or higher
- **Ollama**: For local LLM inference
- **Docker** (optional): For containerized deployment

## 🚀 Quick Start

### 1. Install Ollama

First, install Ollama to run local LLMs:

```bash
# Linux
curl -fsSL https://ollama.com/install.sh | sh

# macOS
brew install ollama

# Windows - Download from https://ollama.com/download
```

Pull a model (choose one):

```bash
ollama pull llama2        # 7B parameters, good balance
ollama pull mistral       # 7B parameters, faster
ollama pull phi           # 2.7B parameters, lightweight
```

Start Ollama service:

```bash
ollama serve
```

### 2. Clone and Setup

```bash
# Clone the repository
cd /home/mithlesh/Practice/Python/Assignment

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create environment file
cp .env.example .env
```

### 3. Configure Environment

Edit `.env` file:

```bash
# Application Settings
APP_NAME="PDF QA API"
APP_VERSION="1.0.0"
DEBUG=True

# Server Configuration
HOST=0.0.0.0
PORT=8000

# LLM Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral  # or llama2, phi, etc.

# Paths
UPLOAD_DIR=./uploads
VECTOR_DB_PATH=./data/chromadb
```

### 4. Run the Application

```bash
# Development mode
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or using the main module
cd app
python main.py
```

The API will be available at:
- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 📖 API Usage

### Upload a PDF

```bash
curl -X POST "http://localhost:8000/api/v1/upload" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/your/document.pdf"
```

**Response:**
```json
{
  "message": "PDF uploaded and processed successfully",
  "document_id": "document_a1b2c3d4",
  "filename": "document.pdf",
  "chunks_count": 42
}
```

### Query Documents

```bash
curl -X POST "http://localhost:8000/api/v1/query" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is the main topic of the document?",
    "top_k": 3
  }'
```

**Response:**
```json
{
  "answer": "The document discusses...",
  "context": [
    "relevant paragraph 1",
    "relevant paragraph 2",
    "relevant paragraph 3"
  ],
  "document_ids": ["document_a1b2c3d4"]
}
```

### Health Check

```bash
curl -X GET "http://localhost:8000/api/v1/health"
```

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "ollama_available": true,
  "vector_db_available": true
}
```

## 🐳 Docker Deployment

### Using Docker Compose (Recommended)

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Using Docker Only

```bash
# Build the image
docker build -t pdf-qa-api .

# Run the container
docker run -d \
  -p 8000:8000 \
  -v $(pwd)/uploads:/app/uploads \
  -v $(pwd)/data:/app/data \
  --name pdf-qa-api \
  pdf-qa-api
```

## 🧪 Testing with Python

```python
import requests

# Upload a PDF
with open('document.pdf', 'rb') as f:
    files = {'file': f}
    response = requests.post('http://localhost:8000/api/v1/upload', files=files)
    print(response.json())

# Query the document
query = {
    "question": "What is the main topic?",
    "top_k": 3
}
response = requests.post('http://localhost:8000/api/v1/query', json=query)
print(response.json())
```

## 📁 Project Structure

```
Assignment/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application entry point
│   ├── config.py            # Configuration settings
│   ├── models/              # Pydantic models
│   │   ├── __init__.py
│   │   ├── schemas.py       # Request/Response models
│   │   └── document.py      # Document data models
│   ├── routers/             # API endpoints
│   │   ├── __init__.py
│   │   └── api.py           # Upload, Query, Health endpoints
│   ├── services/            # Business logic
│   │   ├── __init__.py
│   │   ├── pdf_service.py   # PDF processing
│   │   ├── vector_store.py  # ChromaDB integration
│   │   └── llm_service.py   # Ollama LLM integration
│   └── utils/               # Utility functions
│       ├── __init__.py
│       └── file_utils.py    # File operations
├── uploads/                 # Uploaded PDF storage
├── data/                    # ChromaDB persistent storage
├── requirements.txt         # Python dependencies
├── .env.example            # Environment template
├── .gitignore
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## 🔧 Configuration Options

| Variable | Description | Default |
|----------|-------------|---------|
| `OLLAMA_MODEL` | Local LLM model to use | `llama2` |
| `OLLAMA_BASE_URL` | Ollama service URL | `http://localhost:11434` |
| `CHUNK_SIZE` | Text chunk size for processing | `1000` |
| `CHUNK_OVERLAP` | Overlap between chunks | `200` |
| `MAX_UPLOAD_SIZE` | Max PDF size in bytes | `10485760` (10MB) |
| `ENABLE_CACHE` | Cache processed documents | `True` |
| `EMBEDDING_MODEL` | Sentence transformer model | `all-MiniLM-L6-v2` |

## 🎯 Key Features Explained

### 1. Smart Chunking
- Uses `RecursiveCharacterTextSplitter` from LangChain
- Maintains context with configurable overlap
- Preserves page numbers for citation

### 2. Document Caching
- Checks if document already exists before re-embedding
- Uses content hash for unique identification
- Significantly reduces processing time for duplicate uploads

### 3. Local LLM Integration
- **No API keys required**
- **Complete data privacy** - everything runs locally
- Supports any Ollama model (llama2, mistral, phi, etc.)
- Streaming support for future enhancements

### 4. Vector Search
- ChromaDB for efficient similarity search
- Sentence transformers for embeddings
- Persistent storage for data retention

## 🚀 Performance Tips

1. **Choose the right model**:
   - `phi`: Fastest, smallest (2.7B)
   - `mistral`: Good balance (7B)
   - `llama2`: More accurate (7B)

2. **Adjust chunk size**: Smaller chunks = more precise but slower

3. **GPU acceleration**: Ollama automatically uses GPU if available

## 🛠️ Troubleshooting

### Ollama not available
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama service
ollama serve
```

### Import errors
```bash
# Ensure all dependencies are installed
pip install -r requirements.txt --upgrade
```

### ChromaDB issues
```bash
# Clear the vector database
rm -rf data/chromadb/*
```

## 📝 API Documentation

Full interactive API documentation is available at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🔐 Security Considerations

For production deployment:

1. **Set file size limits** to prevent abuse
2. **Add authentication** to endpoints
3. **Configure CORS** properly
4. **Use HTTPS** for secure communication
5. **Sanitize file uploads** to prevent malicious files
6. **Rate limiting** to prevent DoS

## 🤝 Contributing

This is a demonstration project. For improvements:
1. Add proper authentication
2. Implement rate limiting
3. Add more LLM providers
4. Support more document formats
5. Add streaming responses

## 📄 License

MIT License - Feel free to use and modify as needed.

## 🙏 Acknowledgments

- **FastAPI** - Modern web framework
- **Ollama** - Local LLM runtime
- **LangChain** - LLM orchestration
- **ChromaDB** - Vector database
- **PyMuPDF** - PDF processing

## 📞 Support

For issues or questions:
1. Check the `/health` endpoint
2. Review logs for error messages
3. Ensure Ollama is running with a pulled model
4. Verify all dependencies are installed

---

**Built with ❤️ using Python, FastAPI, and Local LLMs**
