"""LLM Generator module invoking Gemini or OpenAI API with deterministic temp=0.0."""

import logging
import os
import re
from typing import Dict, List, Optional, Any

from src.generation.prompts import (
    build_rag_prompt,
    extract_primary_source_metadata,
)

logger = logging.getLogger(__name__)


def generate_answer_fallback(
    query: str, context_chunks: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Deterministic factual response generator used when external LLM API keys are not set.
    Extracts key numerical metrics and factual sentences directly from Top-1 context chunk.
    Enforces strict <= 3 sentence limit.
    """
    primary_url, source_name, last_updated_date = extract_primary_source_metadata(context_chunks)

    if not context_chunks:
        answer_text = (
            f"I could not find verified facts for this query in my corpus. "
            f"Please check official details at [{source_name}]({primary_url}).\n"
            f"Last updated from sources: {last_updated_date}"
        )
        return {
            "text": answer_text,
            "primary_url": primary_url,
            "source_name": source_name,
            "last_updated_date": last_updated_date,
            "model_used": "fallback-grounded-extractor",
        }

    top_chunk_text = context_chunks[0].get("text", "")
    # Clean section header lines
    clean_lines = [line.strip() for line in top_chunk_text.split("\n") if line.strip() and not line.startswith("[")]
    fact_text = " ".join(clean_lines) if clean_lines else top_chunk_text

    # Extract single primary factual sentence from chunk
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", fact_text) if s.strip()]
    first_sentence = sentences[0] if sentences else "Factual details are available in official disclosures."
    if not first_sentence.endswith("."):
        first_sentence += "."

    # 3 sentences total: [Fact]. [Citation]. \n[Footer].
    answer_text = (
        f"{first_sentence} "
        f"For official scheme details, see [{source_name}]({primary_url}).\n"
        f"Last updated from sources: {last_updated_date}"
    )

    return {
        "text": answer_text,
        "primary_url": primary_url,
        "source_name": source_name,
        "last_updated_date": last_updated_date,
        "model_used": "fallback-grounded-extractor",
    }


def generate_answer_with_llm(
    query: str, context_chunks: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Generate factual RAG response using Gemini API or OpenAI API with temp=0.0.
    Falls back to deterministic extraction if no API key is available.
    """
    prompt_text, (primary_url, source_name, last_updated_date) = build_rag_prompt(query, context_chunks)

    gemini_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    openai_key = os.environ.get("OPENAI_API_KEY")

    if gemini_key:
        try:
            logger.info("Generating response using Gemini API (temp=0.0)...")
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=gemini_key)
            response = client.models.generate_content(
                model="gemini-1.5-flash",
                contents=prompt_text,
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    max_output_tokens=300,
                ),
            )
            raw_text = response.text.strip() if response and response.text else ""

            if raw_text:
                return {
                    "text": raw_text,
                    "primary_url": primary_url,
                    "source_name": source_name,
                    "last_updated_date": last_updated_date,
                    "model_used": "gemini-1.5-flash",
                }
        except Exception as e:
            logger.error(f"Gemini API generation error: {e}. Using deterministic fallback.")

    elif openai_key:
        try:
            logger.info("Generating response using OpenAI API (temp=0.0)...")
            import openai

            client = openai.OpenAI(api_key=openai_key)
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt_text}],
                temperature=0.0,
                max_tokens=300,
            )
            raw_text = response.choices[0].message.content.strip()

            if raw_text:
                return {
                    "text": raw_text,
                    "primary_url": primary_url,
                    "source_name": source_name,
                    "last_updated_date": last_updated_date,
                    "model_used": "gpt-4o-mini",
                }
        except Exception as e:
            logger.error(f"OpenAI API generation error: {e}. Using deterministic fallback.")

    # Fallback if no LLM API keys configured or call failed
    logger.info("No external LLM API key detected or call failed. Utilizing grounded fallback generator.")
    return generate_answer_fallback(query, context_chunks)
