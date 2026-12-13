"""Grounded answer generation with source citations."""

from typing import Any

from src.llm import BaseLLM, LLMResponse

REFUSAL_MESSAGE = "I don't have enough information in the documents to answer that."

GROUNDED_PROMPT_TEMPLATE = """You are a precise document question-answering assistant.
Answer the user's question ONLY using the provided context below.
Do NOT use any outside knowledge or make assumptions.
If the context does not contain enough information to answer the question, respond with exact text:
{refusal_message}

When you answer, cite your sources inline using the format [source_doc, p.page].

Context:
{context}

Question: {question}

Answer:"""


def build_context(chunks: list[dict[str, Any]]) -> str:
    """Format retrieved chunks into a numbered context block with source metadata."""
    parts = []
    for i, chunk in enumerate(chunks, start=1):
        parts.append(
            f"[{i}] Source: {chunk['source_doc']} (Page {chunk['page']})\n{chunk['text']}"
        )
    return "\n\n".join(parts)


def generate_answer(
    question: str,
    chunks: list[dict[str, Any]],
    llm: BaseLLM,
    temperature: float = 0.0,
    max_tokens: int = 512,
) -> LLMResponse:
    """Generate a grounded answer from retrieved chunks."""
    if not chunks:
        return LLMResponse(text=REFUSAL_MESSAGE)

    context = build_context(chunks)
    prompt = GROUNDED_PROMPT_TEMPLATE.format(
        refusal_message=REFUSAL_MESSAGE,
        context=context,
        question=question,
    )
    return llm.generate(prompt=prompt, temperature=temperature, max_tokens=max_tokens)
