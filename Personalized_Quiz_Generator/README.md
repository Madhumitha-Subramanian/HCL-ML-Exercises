# QuizCraft — Personalized Quiz Generator & AI Study Tutor

**QuizCraft** is an end-to-end Retrieval-Augmented Generation (RAG) and agentic AI study assistant built with **FastAPI**, **Streamlit**, **ChromaDB**, **LangChain**, and **Google Gemini**. Upload any PDF study material to index its content, generate difficulty-calibrated quizzes (MCQs & Short Answer), get context-grounded answer evaluations, and interact with a routing-enabled AI study tutor.

---

## Key Features

* **PDF Ingestion with OCR Fallback:** Extracts text from digital PDFs using **PyMuPDF (`fitz`)** and automatically falls back to **Tesseract OCR (`pytesseract`)** for scanned or image-heavy pages.
* **Semantic Chunking & Vector Search:** Splits documents into overlapping chunks, generates dense vector embeddings with **SentenceTransformers (`all-MiniLM-L6-v2`)**, and stores them persistently in **ChromaDB**.
* **Difficulty-Calibrated Quiz Generation:** Generates **Easy**, **Medium**, and **Hard** questions (**MCQ** and **Short Answer**) grounded strictly in retrieved study passages using structured JSON outputs.
* **Context-Grounded Answer Evaluation Agent:** Evaluates student short answers semantically against retrieved PDF context and reference answers, returning a structured score, verdict, and actionable feedback.
* **Intent-Routing AI Study Tutor:** Uses **LangChain LCEL** with **Pydantic** structured routing (`RouteDecision`) to classify user turns (`search_and_answer`, `generate_practice`, `conversational`) and deliver grounded explanations.
* **Multi-Key & Model Fallback:** Automatically rotates across configured Gemini API keys and candidate models (`gemini-3.5-flash-lite`, `gemini-3.8-flash`) to handle transient rate limits (`429` / `503`).

---

## Tech Stack

* **Backend & API Orchestration:** FastAPI, Uvicorn, Pydantic
* **Frontend UI:** Streamlit
* **PDF & OCR Pipeline:** PyMuPDF (`fitz`), Tesseract OCR (`pytesseract`), Pillow
* **RAG & Vector Store:** SentenceTransformers (`all-MiniLM-L6-v2`), ChromaDB
* **LLM & Agent Framework:** Google GenAI SDK (`google-genai`), LangChain (`langchain`, `langchain-core`, `langchain-google-genai`)

---

## Project Structure

```text
Personalized_Quiz_Generator/
├── backend/
│   ├── __init__.py
│   ├── api.py               # FastAPI endpoints & service orchestrator
│   ├── pdf_loader.py        # PDF extraction with OCR fallback
│   ├── text_splitter.py     # Overlapping text chunking
│   ├── vector_store.py      # ChromaDB indexing & semantic retrieval
│   ├── quiz_generator.py    # Grounded MCQ & short-answer generator
│   ├── eval_agent.py        # Semantic short-answer evaluation agent
│   └── chat_agent.py        # LCEL intent router & AI study tutor
├── frontend/
│   └── app.py               # Streamlit web interface
├── dataset/
│   └── chroma_db/           # Persistent ChromaDB vector store
├── .env                     # Environment variables (ignored in Git)
├── .gitignore
├── requirements.txt
└── README.md
