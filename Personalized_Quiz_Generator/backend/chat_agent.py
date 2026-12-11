import os
from typing import Literal
from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from backend.quiz_generator import generate_quiz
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

class RouteDecision(BaseModel):
    action: Literal["search_and_answer", "generate_practice", "conversational"] = Field(
        default="search_and_answer"
    )
    search_query: str = Field(default="")
    num_questions: int = Field(default=2, ge=1, le=5)


def _get_llm(temperature: float = 0.3, structured_schema=None):
    """Creates a LangChain Gemini chat model with optional structured output."""
    llm = ChatGoogleGenerativeAI(
        model=MODEL_CANDIDATES[0],
        google_api_key=API_KEYS[0],
        temperature=temperature,
    )
    if structured_schema is not None:
        return llm.with_structured_output(structured_schema)
    return llm


def _invoke_with_fallback(prompt: ChatPromptTemplate, payload: dict, temperature: float = 0.3, structured_schema=None):
    """Runs a LangChain chain across MODEL_CANDIDATES if a model fails."""
    last_error = None
    for key in API_KEYS:
        for model_name in MODEL_CANDIDATES:
            try:
                llm = ChatGoogleGenerativeAI(
                    model=model_name,
                    google_api_key=key,
                    temperature=temperature,
                )
                if structured_schema is not None:
                    chain = prompt | llm.with_structured_output(structured_schema)
                else:
                    chain = prompt | llm | StrOutputParser()
                return chain.invoke(payload)
            except Exception as e:
                last_error = e
                continue

    raise RuntimeError(f"All models failed in chat_agent. Last error: {last_error}")


def decide_agent_action(user_message: str, chat_history: list) -> dict:
    """Router step using LangChain structured output to pick the right agent action."""
    recent_history = chat_history[-4:] if chat_history else []
    history_str = "\n".join([f"{m['role']}: {m['content']}" for m in recent_history])

    router_prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are an intelligent routing controller for an AI Study Assistant. "
            "Analyze the user's latest message and recent history, then choose one action:\n"
            "- 'search_and_answer': Conceptual question, explanation, summary, definition, or doubt from study material.\n"
            "- 'generate_practice': User explicitly asks for practice MCQs or a quick mini-quiz.\n"
            "- 'conversational': Simple greeting ('hi', 'thanks') or rephrasing the previous reply without needing new PDF facts.\n"
            "Also resolve pronouns ('it', 'this') into a concise search_query.",
        ),
        (
            "human",
            "Recent History:\n{history_str}\n\nUser Message:\n\"{user_message}\"",
        ),
    ])

    decision: RouteDecision = _invoke_with_fallback(
        router_prompt,
        {
            "history_str": history_str if history_str else "None",
            "user_message": user_message,
        },
        temperature=0.2,
        structured_schema=RouteDecision,
    )
    data = decision.model_dump()
    if not data.get("search_query"):
        data["search_query"] = user_message
    return data


def run_chat_agent(user_message: str, chat_history: list = None) -> dict:
    """Main LangChain agentic pipeline: Route -> Execute Tool -> Return Grounded Response."""
    if chat_history is None:
        chat_history = []

    decision = decide_agent_action(user_message, chat_history)
    action = decision.get("action", "search_and_answer")
    search_query = decision.get("search_query") or user_message

    # Tool 1: Generate instant practice MCQs
    if action == "generate_practice":
        num_q = min(max(int(decision.get("num_questions", 2)), 1), 5)
        try:
            quiz = generate_quiz(
                topic=search_query,
                difficulty="Medium",
                num_questions=num_q,
                question_type="MCQ",
            )
            lines = [f"Here are **{num_q} practice question(s)** on **{search_query}**:\n"]
            for q in quiz.get("questions", []):
                lines.append(f"**Q{q['id']}. {q['question']}** *(Ref: {q.get('page_reference', 'PDF')})*")
                for opt_k, opt_v in q.get("options", {}).items():
                    lines.append(f"- **{opt_k}:** {opt_v}")
                lines.append(f"> **Answer:** {q['correct_answer']} — {q['explanation']}\n")

            return {
                "reply": "\n".join(lines),
                "action_taken": "generate_practice",
                "sources": [],
            }
        except Exception:
            action = "search_and_answer"

    recent_history = chat_history[-6:]
    history_str = "\n".join([f"{m['role'].capitalize()}: {m['content']}" for m in recent_history])

    # Tool 2: Conversational reply
    if action == "conversational":
        conv_prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a friendly, helpful AI Study Tutor. Respond naturally and concisely."),
            ("human", "Conversation so far:\n{history_str}\n\nUser: {user_message}"),
        ])
        reply = _invoke_with_fallback(
            conv_prompt,
            {"history_str": history_str, "user_message": user_message},
            temperature=0.3,
        )
        return {
            "reply": reply,
            "action_taken": "conversational",
            "sources": [],
        }

    # Tool 3: Search PDF Vector Store + Grounded Tutor Response
    chunks = search_relevant_chunks(search_query, top_k=3)
    sources = [c["pages"] for c in chunks]

    context_blocks = [
        f"--- Source ({c['pages']}, Relevance: {c['similarity_score']}) ---\n{c['text']}"
        for c in chunks
    ]
    context_str = "\n\n".join(context_blocks) if context_blocks else "No matching document sections found."

    tutor_prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are an expert, supportive AI Study Tutor helping a student understand their uploaded course material.\n"
            "Instructions:\n"
            "1. Answer clearly using the retrieved document context. Do not include page numbers, page ranges, or source citations in your response.\n"
            "2. Break down complex concepts into clear bullet points or simple analogies if helpful.\n"
            "3. If the uploaded document does not contain the answer, respond only with a brief sentence stating that the requested information is not in the uploaded material. Do not provide a general-knowledge answer or any additional explanation.",
        ),
        (
            "human",
            "### RETRIEVED DOCUMENT CONTEXT:\n{context_str}\n\n"
            "### RECENT CHAT HISTORY:\n{history_str}\n\n"
            "### STUDENT QUESTION:\n{user_message}",
        ),
    ])

    reply = _invoke_with_fallback(
        tutor_prompt,
        {
            "context_str": context_str,
            "history_str": history_str if history_str else "None",
            "user_message": user_message,
        },
        temperature=0.3,
    )

    return {
        "reply": reply,
        "action_taken": "search_and_answer",
        "sources": list(dict.fromkeys(sources)),
    }