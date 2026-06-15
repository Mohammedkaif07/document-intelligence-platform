"""
insights/decision_engine.py
Generates business insights from retrieved content.
"""

import re
import google.generativeai as genai
from backend.config import config
from utils.logger import logger

_INSIGHT_PROMPT = """You are a senior business analyst. Based on the document excerpts below,
generate 5 concise, actionable business insights. Focus on:
- Key financial findings and metrics
- Risks or concerns identified
- Strategic recommendations
- Growth opportunities

DOCUMENT EXCERPTS:
{context}

Output as a numbered list. Be specific and professional."""


def generate_insights(retrieved_chunks: list[dict], doc_name: str) -> list[str]:
    if not retrieved_chunks:
        return ["No content available to generate insights."]

    context = "\n\n".join(c["text"][:400] for c in retrieved_chunks[:5])

    if config.GEMINI_API_KEY:
        return _gemini_insights(context)
    return _heuristic_insights(retrieved_chunks)


def _gemini_insights(context: str) -> list[str]:
    try:
        genai.configure(api_key=config.GEMINI_API_KEY)
        model    = genai.GenerativeModel(config.GEMINI_MODEL)
        response = model.generate_content(_INSIGHT_PROMPT.format(context=context))
        text     = response.text.strip()

        items = re.split(r'\n\d+[\.\)]\s+', text)
        items = [i.strip() for i in items if i.strip()]
        logger.info(f"Generated {len(items)} insights")
        return items

    except Exception as e:
        logger.error(f"Gemini insight generation failed: {e}")
        return [f"Insight generation failed: {e}"]


def _heuristic_insights(chunks: list[dict]) -> list[str]:
    insights = []
    for i, chunk in enumerate(chunks[:5], 1):
        sentence = chunk["text"].split(".")[0].strip()
        if len(sentence) > 20:
            insights.append(f"Finding {i}: {sentence}.")
    return insights or ["No significant insights could be extracted."]
