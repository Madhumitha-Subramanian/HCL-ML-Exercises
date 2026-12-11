import os
from typing import List
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from backend.vector_store import search_relevant_chunks

load_dotenv()

from google import genai

API_KEYS = [
    k.strip()
    for k in [os.getenv("GEMINI_API_KEY"), os.getenv("GEMINI_API_KEY_2")]
    if k and k.strip()
]

if not API_KEYS:
    raise ValueError(
        "No Gemini API key found. Set GEMINI_API_KEY (and optionally GEMINI_API_KEY_2) in .env."
    )

client = genai.Client(api_key=API_KEYS[0])

MODEL_CANDIDATES = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
]


def generate_content_with_key_fallback(contents, config=None, models=None):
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
                    code in err_str
                    for code in ("429", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE")
                )
                if not is_transient:
                    raise

    raise RuntimeError(
        f"All API keys and candidate models failed. Last error: {last_error}"
    )


class EvaluationResult(BaseModel):
    score: int = Field(..., ge=0, le=10, description="Score out of 10")
    max_score: int = Field(default=10, description="Maximum possible score")
    verdict: str = Field(..., description="Short verdict such as Correct, Partially Correct, or Needs Improvement")
    strengths: List[str] = Field(default_factory=list, description="Accurate points covered by the student")
    missing_points: List[str] = Field(default_factory=list, description="Key points missed or inaccurate")
    feedback: str = Field(..., description="Clear, constructive feedback")
    page_references: List[str] = Field(default_factory=list, description="Page references from context")


eval_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a strict yet encouraging academic Evaluation Agent. "
        "Evaluate the student's short answer using the reference document context and expected key points.\n"
        "Evaluation Rules:\n"
        "1. Score out of 10 (integer 0 to 10) based on factual accuracy, completeness, and alignment with the context.\n"
        "2. List what the student got right (strengths) and what key details were missed or inaccurate (missing_points).\n"
        "3. Give clear, actionable feedback (feedback) without giving away a full rewrite unless needed.\n"
        "4. Include relevant page references (page_references) from the context.",
    ),
    (
        "human",
        "### TOPIC:\n{topic}\n\n"
        "### QUESTION:\n{question}\n\n"
        "### EXPECTED KEY POINTS:\n{expected_str}\n\n"
        "### REFERENCE CONTEXT:\n{context_str}\n\n"
        "### STUDENT ANSWER:\n{user_answer}",
    ),
])


def evaluate_user_answer(
    question: str,
    user_answer: str,
    topic: str = "",
    key_points_expected: list = None,
) -> dict:
    """
    Evaluates a user's short answer against retrieved PDF context and expected key points
    using LangChain + structured Pydantic output.
    """
    if not user_answer or not user_answer.strip():
        return {
            "score": 0,
            "max_score": 10,
            "verdict": "No Answer Provided",
            "strengths": [],
            "missing_points": key_points_expected or ["Attempt a response based on the topic."],
            "feedback": "No answer provided.",
            "page_references": [],
        }

    query_text = f"{topic} {question}".strip()
    chunks = search_relevant_chunks(query_text, top_k=3)
    page_refs = list(dict.fromkeys([c["pages"] for c in chunks if c.get("pages")]))

    context_str = (
        "\n\n".join(
            [f"--- Source ({c.get('pages', 'PDF')}) ---\n{c.get('text', '')}" for c in chunks]
        )
        if chunks
        else "No additional PDF context retrieved."
    )

    expected_str = (
        "\n".join([f"- {pt}" for pt in key_points_expected])
        if key_points_expected
        else "Evaluate accuracy and completeness against the document context."
    )

    last_error = None
    for api_key in API_KEYS:
        for model_name in MODEL_CANDIDATES:
            try:
                llm = ChatGoogleGenerativeAI(
                    model=model_name,
                    google_api_key=api_key,
                    temperature=0.2,
                ).with_structured_output(EvaluationResult)

                chain = eval_prompt | llm
                parsed: EvaluationResult = chain.invoke({
                    "topic": topic or "General",
                    "question": question,
                    "expected_str": expected_str,
                    "context_str": context_str,
                    "user_answer": user_answer,
                })

                result = parsed.model_dump()
                if not result.get("page_references") and page_refs:
                    result["page_references"] = page_refs
                result["max_score"] = 10
                return result
            except Exception as e:
                last_error = e
                continue

    raise RuntimeError(f"All models failed in eval_agent. Last error: {last_error}")