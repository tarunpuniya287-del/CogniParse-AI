# 🧠 CogniParse AI

**CogniParse AI** is an intelligent document processing engine that bridges the gap between raw unstructured data (PDFs) and actionable business insights. It automates information extraction, summarization, and query-based analysis.

---

## 🛠 Tech Stack

| Component | Technology |
|-----------|------------|
| **Backend & ML Engine** | FastAPI (Python) |
| **Database** | MongoDB (Metadata storage) |
| **Vector Database** | ChromaDB (Embeddings & RAG) |
| **AI/LLM** | Google Gemini / LangChain |
| **PDF Processing** | PyMuPDF |
| **Frontend** | React.js *(Coming Soon)* |

---

## 🏗 System Architecture

```
User Upload PDF → FastAPI Backend
                     ├─ PyMuPDF (Text Extraction)
                     ├─ LangChain + LLM (Summary/Entities)
                     ├─ ChromaDB (Vector Storage)
                     └─ MongoDB (Metadata)
                          ↓
                    RAG-Powered Q&A
```

---

## 💡 Key Features

✅ **Automated PDF Parsing**: Extract text from uploaded PDFs  
✅ **Intelligent Insights**: Summarize documents and extract key entities  
✅ **RAG-Powered Chat**: Ask questions directly to your documents  
✅ **Production-Ready Pipeline**: Modular design for scalability  

---

## 🚀 How to Run

### 1️⃣ Clone the Repository
```bash
git clone <repo-url>
cd AI-document
```

### 2️⃣ Setup Virtual Environment
```bash
cd ml-engine
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Mac/Linux
```

### 3️⃣ Install Dependencies
```bash
pip install -r requirements.txt
```

### 4️⃣ Configure Environment Variables
```bash
# Copy example env file
copy .env.example .env  # Windows
# cp .env.example .env  # Mac/Linux

# Edit .env and add your API keys:
# - GOOGLE_API_KEY (Get from: https://makersuite.google.com/app/apikey)
```

### 5️⃣ Start MongoDB
Make sure MongoDB is running on `localhost:27017` or update `MONGODB_URI` in `.env`

### 6️⃣ Run the Server
```bash
uvicorn main:app --reload
```

Server will start at: **http://localhost:8000**

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Welcome message |
| `GET` | `/health` | Health check & system status |
| `POST` | `/upload` | Upload PDF and extract text |
| `GET` | `/documents` | List all uploaded documents |
| `GET` | `/document/{id}` | Get specific document details |

### Example: Upload a PDF
```bash
curl -X POST "http://localhost:8000/upload" \
  -F "file=@sample.pdf"
```

---

## 📂 Project Structure

```
AI-document/
├── ml-engine/               # Backend & ML processing
│   ├── main.py             # FastAPI app
│   ├── requirements.txt    # Python dependencies
│   ├── .env.example        # Environment variables template
│   ├── uploads/            # Uploaded PDFs (auto-created)
│   └── __pycache__/        # Python cache
├── frontend/               # React UI (Coming soon)
├── .gitignore
└── README.md
```

---

## 🔧 Development Roadmap

- [x] Week 1: FastAPI setup + File upload + MongoDB integration
- [x] Week 1: PDF text extraction with PyMuPDF
- [ ] Week 2: LLM integration for summarization
- [ ] Week 3: Entity extraction & key insights
- [ ] Week 4: ChromaDB + RAG system for Q&A
- [ ] Week 5: React frontend UI

---

## 🤝 Contributing

This is a portfolio project. Feel free to fork and experiment!

---

## 📝 License

MIT License - Free to use for learning and portfolio purposes.

---

**Built with ❤️ for intelligent document processing**
