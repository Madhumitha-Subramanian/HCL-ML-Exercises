import json
import os
import re
import time
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

from backend.vector_store import search_relevant_chunks

load_dotenv()

# Setup client

# Load available Gemini API keys in order of preference
API_KEYS = [
    k.strip()
    for k in [os.getenv("GEMINI_API_KEY"), os.getenv("GEMINI_API_KEY_2")]
    if k and k.strip()
]

if not API_KEYS:
    raise ValueError("No Gemini API key found. Set GEMINI_API_KEY (and optionally GEMINI_API_KEY_2) in .env.")

# Default client using the primary key
client = genai.Client(api_key=API_KEYS[0])

# Candidate models in order of preference
MODEL_CANDIDATES = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
]


def generate_content_with_key_fallback(contents, config=None, models=None):
    """
    Tries candidate models across available API keys.
    Falls back to the next key if a key hits quota/rate limit (429) or overload (503).
    """
    model_list = models or MODEL_CANDIDATES
    last_error = None

    for key_idx, key in enumerate(API_KEYS, start=1):
        active_client = genai.Client(api_key=key) if key_idx > 1 else client
        for model_name in model_list:
            try:
                kwargs = {"model": model_name, "contents": contents}
                if config is not None:
                    kwargs["config"] = config
                return active_client.models.generate_content(**kwargs)
            except Exception as exc:
                last_error = exc
                err_str = str(exc)
                is_transient = any(
                    code in err_str for code in ("429", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE")
                )
                if not is_transient:
                    raise

    raise RuntimeError(f"All API keys and candidate models failed. Last error: {last_error}")

DIFFICULTY_GUIDELINES = {
    "Easy": (
        "Focus on fundamental definitions, core terminology, direct facts, "
        "and basic syntax explicitly mentioned in the text. Distractors should be obviously distinct."
    ),
    "Medium": (
        "Focus on conceptual understanding, comparing two techniques, interpreting small code blocks, "
        "or applying an algorithm to a simple scenario. Distractors should represent common conceptual misunderstandings."
    ),
    "Hard": (
        "Focus on algorithmic edge cases, mathematical foundations, performance trade-offs, "
        "hyperparameter tuning, and debugging subtle bugs. Distractors should be plausible and require deep reasoning to eliminate."
    )
}


def build_generation_prompt(context: str, topic: str, difficulty: str, num_questions: int, question_type: str) -> str:
    """Builds a structured prompt instructing the model to generate questions adhering to schema."""
    difficulty_rule = DIFFICULTY_GUIDELINES.get(difficulty, DIFFICULTY_GUIDELINES["Medium"])

    if question_type == "MCQ":
        format_spec = """
Each question in the 'questions' array MUST have this exact JSON structure:
{
  "id": 1,
  "question": "Clear question text?",
  "options": {
    "A": "Option A text",
    "B": "Option B text",
    "C": "Option C text",
    "D": "Option D text"
  },
  "correct_answer": "A",
  "explanation": "Concise reasoning why the answer is correct.",
  "page_reference": "Pages X - Y"
}
"""
    else:  # Short Answer
        format_spec = """
Each question in the 'questions' array MUST have this exact JSON structure:
{
  "id": 1,
  "question": "Concise, conceptual prompt?",
  "sample_answer": "Model answer covering key points.",
  "key_points_expected": ["Point 1", "Point 2"],
  "page_reference": "Pages X - Y"
}
"""

    prompt = f"""You are an expert tutor and assessment creator grounded strictly in the provided reference context.
Your task is to generate a {difficulty}-level assessment quiz on the topic "{topic}" strictly grounded in the provided reference text.

### CONTEXT MATERIAL:
{context}

### ASSESSMENT CRITERIA:
- Difficulty Level: {difficulty}
- Difficulty Directive: {difficulty_rule}
- Question Type: {question_type}
- Total Questions: {num_questions}

### STRICT GROUNDING RULES:
1. Every question and answer must be verifiable using ONLY the facts and concepts in the CONTEXT.
2. Do not invent formulas, libraries, or concepts not present in the context.
3. Attribute each question to the page ranges provided in the context headers.

### OUTPUT SPECIFICATION:
Return valid JSON only. Do not add markdown backticks (like ```json), commentary, or extra text.
Root object schema:
{{
  "topic": "{topic}",
  "difficulty": "{difficulty}",
  "question_type": "{question_type}",
  "questions": [...]
}}

{format_spec}
"""
    return prompt


def generate_quiz(topic: str, difficulty: str = "Medium", num_questions: int = 3, question_type: str = "MCQ") -> dict:
    """Retrieves relevant context chunks and prompts Gemini to generate a structured quiz."""
    # 1. Retrieve top 3 relevant chunks from ChromaDB
    chunks = search_relevant_chunks(topic, top_k=3)
    if not chunks:
        raise ValueError(f"No context found in vector database for topic: {topic}")

    # Combine chunk texts with metadata headers
    context_blocks = []
    for c in chunks:
        context_blocks.append(f"--- Context Segment ({c['pages']}) ---\n{c['text']}")
    context_str = "\n\n".join(context_blocks)

    # 2. Build Prompt
    prompt = build_generation_prompt(
        context=context_str,
        topic=topic,
        difficulty=difficulty,
        num_questions=num_questions,
        question_type=question_type
    )

    # 3. Request LLM response with exponential backoff retry + fallback across models
    raw_text = None
    last_error = None
    max_retries_per_model = 3

    for model_name in MODEL_CANDIDATES:
        for attempt in range(max_retries_per_model + 1):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        response_mime_type="application/json"
                    )
                )
                raw_text = response.text.strip()
                break
            except Exception as e:
                last_error = e
                msg = str(e).lower()
                is_busy = any(k in msg for k in ("503", "unavailable", "429", "high demand", "overloaded"))
                if is_busy and attempt < max_retries_per_model:
                    time.sleep(1.0 * (2 ** attempt))  # 1s, 2s, 4s
                    continue
                break

        if raw_text is not None:
            break

    if not raw_text:
        raise RuntimeError(f"All candidate models failed. Last error: {last_error}")

    # Parse and return JSON
    try:
        quiz_data = json.loads(raw_text)
        return quiz_data
    except json.JSONDecodeError:
        # Fallback regex strip if model included markdown wrappers
        clean_json = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.MULTILINE)
        return json.loads(clean_json)


if __name__ == "__main__":
    print("Testing Quiz Generation with Gemini API...")
    sample_topic = "K-Means Clustering"
    
    quiz = generate_quiz(
        topic=sample_topic,
        difficulty="Medium",
        num_questions=2,
        question_type="MCQ"
    )

    print("\n" + "=" * 50)
    print(f"Topic: {quiz.get('topic')} | Difficulty: {quiz.get('difficulty')}")
    print("=" * 50)
    
    for q in quiz.get("questions", []):
        print(f"\nQ{q['id']}: {q['question']} ({q.get('page_reference')})")
        for opt_key, opt_val in q.get("options", {}).items():
            print(f"   [{opt_key}] {opt_val}")
        print(f"Correct Answer: {q.get('correct_answer')}")
        print(f"Explanation: {q.get('explanation')}")