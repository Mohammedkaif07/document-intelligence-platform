"""
generation/generator.py
Generates grounded answers using Gemini API.
Falls back to rule-based if API key not set.
"""

import re
import google.generativeai as genai
from backend.config import config
from utils.logger import logger

if config.GEMINI_API_KEY:
    genai.configure(api_key=config.GEMINI_API_KEY)
    _gemini = genai.GenerativeModel(config.GEMINI_MODEL)
    logger.info(f"Gemini configured: {config.GEMINI_MODEL}")
else:
    _gemini = None
    logger.warning("GEMINI_API_KEY not set — using rule-based fallback")


_PROMPT = """You are a financial analyst. The context below contains excerpts from a business document or annual report.

CONTEXT:
{context}

QUESTION:
{question}

INSTRUCTIONS:
- Read the context carefully including all tables and numbers.
- Financial tables show segment data and consolidated totals in millions of dollars.
- The "Consolidated" row represents total company figures.
- Extract the specific answer directly from the context provided.
- If you find relevant numbers or data in the context, use them in your answer.
- Be specific — include actual numbers, figures, and dates from the context.
- Only say insufficient information if the answer is truly not present anywhere in the context.
- End your answer with: CONFIDENCE: <number 0-100>

ANSWER:"""


def generate_answer(question: str, retrieved_chunks: list[dict], doc_name: str = "document") -> dict:
    if not retrieved_chunks:
        return {
            "answer":     "No relevant chunks retrieved. Please upload a document and try again.",
            "confidence": 0.0,
            "method":     "rule_based",
        }

    context = "\n\n---\n\n".join(
        f"[Chunk {c['chunk_index'] + 1}]\n{c['text']}"
        for c in retrieved_chunks
    )

    if _gemini:
        return _generate_gemini(question, context)
    return _generate_rule_based(question, retrieved_chunks)


def _generate_gemini(question: str, context: str) -> dict:
    try:
        prompt   = _PROMPT.format(context=context, question=question)
        response = _gemini.generate_content(prompt)
        text     = response.text.strip()

        confidence = _parse_confidence(text)
        answer     = _strip_confidence_line(text)

        logger.info(f"Gemini answer generated (confidence={confidence})")
        return {"answer": answer, "confidence": confidence, "method": "gemini"}

    except Exception as e:
        logger.error(f"Gemini failed: {e} — falling back to rule-based")
        return _generate_rule_based_from_context(question, context)


def _generate_rule_based(question: str, chunks: list[dict]) -> dict:
    q_words = set(re.findall(r'\b\w{3,}\b', question.lower()))
    stop    = {"the","and","for","are","was","were","this","that","with","from",
               "what","does","did","has","have","how","many","much"}
    q_words -= stop

    hits = []
    for c in chunks:
        found = [w for w in q_words if w in c["text"].lower()]
        if found:
            hits.append((c, found))

    if hits:
        _, top_hits = hits[0]
        kw     = ", ".join(f"**{h}**" for h in top_hits[:5])
        answer = (
            f"The document contains information relevant to your question.\n\n"
            f"Key terms found: {kw}.\n\n"
            f"See the cited chunks below for full context."
        )
        confidence = min(90.0, 50.0 + len(hits) * 10)
    else:
        answer     = "The retrieved sections do not directly address your question."
        confidence = 20.0

    return {"answer": answer, "confidence": confidence, "method": "rule_based"}


def _generate_rule_based_from_context(question: str, context: str) -> dict:
    return _generate_rule_based(question, [{"chunk_index": 0, "text": context, "score": 1.0}])


def _parse_confidence(text: str) -> float:
    match = re.search(r'CONFIDENCE:\s*(\d+)', text, re.IGNORECASE)
    if match:
        return float(min(int(match.group(1)), 100))
    return 75.0


def _strip_confidence_line(text: str) -> str:
    return re.sub(r'\s*CONFIDENCE:\s*\d+\s*$', '', text, flags=re.IGNORECASE).strip()
