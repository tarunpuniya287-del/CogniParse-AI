from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from bson import ObjectId
import os
import shutil
import json
from datetime import datetime
from pathlib import Path
from pypdf import PdfReader
from typing import Optional, List, Dict
from dotenv import load_dotenv
from pydantic import BaseModel

# Optional: AI Integration
try:
    from langchain_huggingface import HuggingFaceEndpoint
    HF_AVAILABLE = True
except ImportError:
    HF_AVAILABLE = False
    print("⚠️  langchain-huggingface not installed. Run: pip install langchain-huggingface")
    print(" huggingface-hub not installed. Run: pip install huggingface-hub")

# Load environment variables
load_dotenv()

# Initialize FastAPI
app = FastAPI(
    title="CogniParse AI",
    description="Intelligent Document Processing Engine",
    version="1.0.0"
)

# CORS Configuration (for React frontend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB Connection
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
DATABASE_NAME = os.getenv("DATABASE_NAME", "CogniDB")

try:
    client = MongoClient(MONGODB_URI)
    db = client[DATABASE_NAME]
    collection = db["file_records"]
    print(f" Connected to MongoDB: {DATABASE_NAME}")
except Exception as e:
    print(f" MongoDB connection failed: {e}")

# File Upload Configuration
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", 10))
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

# HuggingFace Configuration
HF_API_KEY = os.getenv("HUGGINGFACE_API_KEY")
llm_client = None

if HF_AVAILABLE and HF_API_KEY:
    try:
        # Using google/flan-t5-xxl - reliable and free
        llm_client = HuggingFaceEndpoint(
            repo_id="google/flan-t5-xxl",
            huggingfacehub_api_token=HF_API_KEY,
            max_new_tokens=512,
            temperature=0.7
        )
        print("✅ HuggingFace AI initialized (FLAN-T5-XXL)")
    except Exception as e:
        print(f"⚠️  Failed to initialize HuggingFace: {e}")
elif not HF_AVAILABLE:
    print("⚠️  langchain-huggingface not installed - AI features disabled")
    print("   Run: pip install langchain-huggingface")
else:
    print("⚠️  HUGGINGFACE_API_KEY not found in .env - AI features disabled")


# ============= PYDANTIC MODELS =============

class QuestionRequest(BaseModel):
    question: str

class EntityResponse(BaseModel):
    names: List[str]
    dates: List[str]
    amounts: List[str]
    locations: List[str]
    organizations: List[str]


# ============= ROUTES =============

@app.get('/')
def root():
    return {
        "message": " CogniParse AI - Intelligent Document Processing Engine",
        "status": "active",
        "version": "1.0.0"
    }


@app.get('/health')
def health_check():
    """Health check endpoint"""
    try:
        # Check MongoDB connection
        client.server_info()
        db_status = "connected"
    except:
        db_status = "disconnected"
    
    return {
        "status": "healthy",
        "database": db_status,
        "upload_dir": str(UPLOAD_DIR.absolute()),
        "max_file_size_mb": MAX_FILE_SIZE_MB
    }


@app.post('/upload')
async def upload_pdf(file: UploadFile = File(...)):
    """
    Upload a PDF file and extract text content
    
    - Validates file type and size
    - Saves file to uploads directory
    - Extracts text using PyMuPDF
    - Stores metadata in MongoDB
    """
    
    # Validate file extension
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Validate file size
    file.file.seek(0, 2)  # Move to end of file
    file_size = file.file.tell()  # Get file size
    file.file.seek(0)  # Reset to beginning
    
    if file_size > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE_MB}MB"
        )
    
    try:
        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = f"{timestamp}_{file.filename}"
        file_path = UPLOAD_DIR / safe_filename
        
        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Extract text using pypdf
        extracted_text = ""
        page_count = 0
        
        try:
            reader = PdfReader(file_path)
            page_count = len(reader.pages)
            
            for page_num, page in enumerate(reader.pages):
                text = page.extract_text()
                extracted_text += f"\n--- Page {page_num + 1} ---\n{text}"
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"PDF parsing error: {str(e)}")
        
        # Store metadata in MongoDB
        document_record = {
            "filename": file.filename,
            "saved_filename": safe_filename,
            "file_path": str(file_path),
            "file_size_bytes": file_size,
            "file_size_mb": round(file_size / (1024 * 1024), 2),
            "page_count": page_count,
            "text_length": len(extracted_text),
            "upload_timestamp": datetime.now(),
            "status": "processed",
            "extracted_text": extracted_text[:5000]  # Store first 5000 chars in DB
        }
        
        result = collection.insert_one(document_record)
        
        return {
            "message": "✅ File uploaded and processed successfully",
            "file_id": str(result.inserted_id),
            "filename": file.filename,
            "file_size_mb": document_record["file_size_mb"],
            "page_count": page_count,
            "text_preview": extracted_text[:500] + "..." if len(extracted_text) > 500 else extracted_text
        }
    
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@app.get('/documents')
def list_documents():
    """List all uploaded documents"""
    try:
        documents = list(collection.find({}, {
            "filename": 1,
            "file_size_mb": 1,
            "page_count": 1,
            "upload_timestamp": 1,
            "status": 1,
            "_id": 1
        }).sort("upload_timestamp", -1))
        
        # Convert ObjectId to string
        for doc in documents:
            doc["_id"] = str(doc["_id"])
        
        return {
            "count": len(documents),
            "documents": documents
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get('/document/{document_id}')
def get_document(document_id: str):
    """Get details of a specific document"""
    try:
        document = collection.find_one({"_id": ObjectId(document_id)})
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        document["_id"] = str(document["_id"])
        return document
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============= AI-POWERED ENDPOINTS =============

@app.post('/summarize/{document_id}')
async def summarize_document(document_id: str):
    """
    Generate an AI-powered summary of the document
    
    Uses HuggingFace LLM to create a concise summary with:
    - Main topic and purpose
    - Key points (3-5 bullet points)
    - Document type classification
    """
    if not llm_client:
        raise HTTPException(status_code=503, detail="AI service not configured. Add HUGGINGFACE_API_KEY to .env")
    
    try:
        # Clean document_id (remove quotes if present)
        document_id = document_id.strip('"').strip("'")
        
        # Get document from database
        document = collection.find_one({"_id": ObjectId(document_id)})
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        extracted_text = document.get('extracted_text', '')
        if not extracted_text:
            raise HTTPException(status_code=400, detail="No text content found in document")
        
        # Generate summary using HuggingFace
        prompt = f"""Summarize this document in a structured format:
        
Document: {extracted_text[:2000]}

Provide:
1. Document Type
2. Main Purpose
3. Key Points

Summary:"""
        
        try:
            summary_text = llm_client.invoke(prompt)
        except Exception as llm_error:
            # If LLM fails, provide a basic summary
            summary_text = f"""Document Type: Unknown
Main Purpose: This document contains {len(extracted_text.split())} words across {document.get('page_count', 0)} pages.
Key Points: 
- File: {document.get('filename')}
- Size: {document.get('file_size_mb')} MB
- Uploaded: {document.get('upload_timestamp')}

Note: AI summarization unavailable. Error: {str(llm_error)}"""
        
        # Store summary in database
        collection.update_one(
            {"_id": ObjectId(document_id)},
            {
                "$set": {
                    "summary": summary_text,
                    "summary_generated_at": datetime.now()
                }
            }
        )
        
        return {
            "document_id": document_id,
            "filename": document.get('filename'),
            "summary": summary_text,
            "generated_at": datetime.now().isoformat()
        }
    
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Summarization failed: {str(e)}")


@app.post('/extract-entities/{document_id}')
async def extract_entities(document_id: str):
    """
    Extract key entities from the document
    
    Identifies:
    - Person names
    - Dates
    - Monetary amounts
    - Locations
    - Organizations
    """
    if not llm_client:
        raise HTTPException(status_code=503, detail="AI service not configured. Add HUGGINGFACE_API_KEY to .env")
    
    try:
        # Clean document_id (remove quotes if present)
        document_id = document_id.strip('"').strip("'")
        
        # Get document from database
        document = collection.find_one({"_id": ObjectId(document_id)})
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        extracted_text = document.get('extracted_text', '')
        if not extracted_text:
            raise HTTPException(status_code=400, detail="No text content found in document")
        
        # Extract entities using HuggingFace
        prompt = f"""Extract key information from this document:

Document: {extracted_text[:2000]}

List:
- Person names
- Dates  
- Monetary amounts
- Locations
- Organizations

Entities:"""
        
        try:
            response = llm_client.invoke(prompt)
            # Simple parsing instead of JSON (FLAN-T5 better at this)
            entities = {
                "names": [],
                "dates": [],
                "amounts": [],
                "locations": [],
                "organizations": [],
                "raw_extraction": response.strip()
            }
        except Exception as llm_error:
            entities = {
                "names": [],
                "dates": [],
                "amounts": [],
                "locations": [],
                "organizations": [],
                "error": f"AI extraction unavailable: {str(llm_error)}"
            }
        
        # Store entities in database
        collection.update_one(
            {"_id": ObjectId(document_id)},
            {
                "$set": {
                    "entities": entities,
                    "entities_extracted_at": datetime.now()
                }
            }
        )
        
        return {
            "document_id": document_id,
            "filename": document.get('filename'),
            "entities": entities,
            "extracted_at": datetime.now().isoformat()
        }
    
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Entity extraction failed: {str(e)}")


@app.post('/ask/{document_id}')
async def ask_question(document_id: str, request: QuestionRequest):
    """
    Ask questions about the document
    
    Uses AI to answer specific questions based on document content
    """
    if not llm_client:
        raise HTTPException(status_code=503, detail="AI service not configured. Add HUGGINGFACE_API_KEY to .env")
    
    try:
        # Clean document_id (remove quotes if present)
        document_id = document_id.strip('"').strip("'")
        
        # Get document from database
        document = collection.find_one({"_id": ObjectId(document_id)})
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        extracted_text = document.get('extracted_text', '')
        if not extracted_text:
            raise HTTPException(status_code=400, detail="No text content found in document")
        
        # Answer question using HuggingFace
        prompt = f"""Based on this document, answer the question.

Document: {extracted_text[:2000]}

Question: {request.question}

Answer:"""
        
        try:
            answer = llm_client.invoke(prompt).strip()
        except Exception as llm_error:
            answer = f"Unable to process question. Error: {str(llm_error)}"
        
        return {
            "document_id": document_id,
            "filename": document.get('filename'),
            "question": request.question,
            "answer": answer,
            "answered_at": datetime.now().isoformat()
        }
    
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Question answering failed: {str(e)}")


@app.get('/insights/{document_id}')
async def get_insights(document_id: str):
    """
    Get comprehensive AI insights about the document
    
    Returns all AI-generated data:
    - Summary (if generated)
    - Entities (if extracted)
    - Document metadata
    """
    try:
        document = collection.find_one({"_id": ObjectId(document_id)})
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        insights = {
            "document_id": document_id,
            "filename": document.get('filename'),
            "page_count": document.get('page_count'),
            "file_size_mb": document.get('file_size_mb'),
            "upload_timestamp": document.get('upload_timestamp'),
            "summary": document.get('summary'),
            "summary_generated_at": document.get('summary_generated_at'),
            "entities": document.get('entities'),
            "entities_extracted_at": document.get('entities_extracted_at'),
            "has_ai_processing": bool(document.get('summary') or document.get('entities'))
        }
        
        return insights
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

