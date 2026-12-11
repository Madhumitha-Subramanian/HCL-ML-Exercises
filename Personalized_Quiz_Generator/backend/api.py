import os
import shutil
import tempfile
import traceback
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from backend.pdf_loader import extract_pages_from_pdf
from backend.text_splitter import split_pages_into_chunks
from backend.vector_store import client, embedding_func, COLLECTION_NAME
from backend.quiz_generator import generate_quiz
from backend.chat_agent import run_chat_agent
from backend.eval_agent import evaluate_user_answer

app = FastAPI(title="RAG Quiz Assessment API")

class QuizRequest(BaseModel):
    topic: str
    difficulty: str = "Medium"
    num_questions: int = 3
    question_type: str = "MCQ"

@app.get("/")
def health_check():
    return {"status": "ok", "message": "FastAPI Quiz Generator Backend Running"}

@app.post("/upload-pdf")
def upload_pdf(file: UploadFile = File(...)):
    """Receives an uploaded PDF, extracts text, chunks it, and indexes it into ChromaDB."""
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    # Save to a temporary file
    temp_dir = tempfile.mkdtemp()
    temp_path = os.path.join(temp_dir, file.filename)
    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # 1. Dynamic Extraction (Hybrid PyMuPDF + OCR fallback)
        extracted_pages = extract_pages_from_pdf(temp_path)
        if not extracted_pages:
            raise HTTPException(status_code=400, detail="No readable text found in PDF.")

        # 2. Sliding-Window Chunking
        chunks = split_pages_into_chunks(extracted_pages, chunk_size=700, chunk_overlap=100)
        if not chunks:
            raise HTTPException(status_code=400, detail="Document could not be chunked.")

        # 3. Dynamic ChromaDB Re-indexing
        try:
            client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass  # Collection didn't exist yet

        collection = client.create_collection(
            name=COLLECTION_NAME,
            embedding_function=embedding_func,
            metadata={"hnsw:space": "cosine"}
        )

        documents = [c["text"] for c in chunks]
        metadatas = [{"page_start": c["page_start"], "page_end": c["page_end"]} for c in chunks]
        ids = [f"doc_chunk_{i}" for i in range(len(chunks))]

        batch_size = 64
        for i in range(0, len(documents), batch_size):
            end_idx = min(i + batch_size, len(documents))
            collection.add(
                documents=documents[i:end_idx],
                metadatas=metadatas[i:end_idx],
                ids=ids[i:end_idx]
            )

        return {
            "status": "success",
            "filename": file.filename,
            "total_pages": len(extracted_pages),
            "total_chunks": len(chunks)
        }

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

@app.post("/generate-quiz")
def api_generate_quiz(request: QuizRequest):
    """Retrieves relevant context from ChromaDB and returns structured quiz JSON."""
    try:
        quiz = generate_quiz(
            topic=request.topic,
            difficulty=request.difficulty,
            num_questions=request.num_questions,
            question_type=request.question_type,
        )
        return quiz
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    
class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage] = []

@app.post("/chat")
def api_chat(request: ChatRequest):
    """Agentic chatbot endpoint supporting PDF Q&A, follow-ups, and instant practice MCQs."""
    try:
        history_dicts = [{"role": m.role, "content": m.content} for m in request.history]
        result = run_chat_agent(user_message=request.message, chat_history=history_dicts)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/topics")
def get_chunk_topics():
    """Returns selectable topics derived from indexed ChromaDB chunks."""
    try:
        collection = client.get_collection(
            name=COLLECTION_NAME, embedding_function=embedding_func
        )
        data = collection.get(include=["documents", "metadatas"])
        docs = data.get("documents") or []
        metas = data.get("metadatas") or []

        topics = []
        seen = set()
        for idx, (doc, meta) in enumerate(zip(docs, metas), start=1):
            meta = meta or {}
            p_start = meta.get("page_start", "?")
            p_end = meta.get("page_end", "?")
            # Take first non-empty line or short snippet as a readable label
            lines = [line.strip() for line in (doc or "").splitlines() if line.strip()]
            preview = (lines[0] if lines else f"Chunk {idx}")[:60]
            label = f"Pages {p_start}-{p_end}: {preview}"
            if label not in seen:
                seen.add(label)
                topics.append(label)

        return {"topics": topics}
    except Exception:
        return {"topics": []}

class EvalRequest(BaseModel):
    question: str
    user_answer: str
    topic: str = ""
    key_points_expected: Optional[List[str]] = None


@app.post("/evaluate-answer")
def api_evaluate_answer(request: EvalRequest):
    """Evaluates a user's short answer against retrieved PDF context."""
    try:
        return evaluate_user_answer(
            question=request.question,
            user_answer=request.user_answer,
            topic=request.topic,
            key_points_expected=request.key_points_expected,
        )
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    