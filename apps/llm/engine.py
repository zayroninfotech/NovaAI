import logging
from typing import List, Dict, Any, Generator
from django.conf import settings

logger = logging.getLogger(__name__)

_llm_instance = None


def get_llm():
    global _llm_instance
    if _llm_instance is not None:
        return _llm_instance

    model_name = settings.LLM_MODEL_NAME.lower()

    # Ollama (recommended for local development)
    if hasattr(settings, "OLLAMA_BASE_URL") and settings.OLLAMA_BASE_URL:
        try:
            from langchain_ollama import OllamaLLM
            _llm_instance = OllamaLLM(
                base_url=settings.OLLAMA_BASE_URL,
                model=settings.LLM_MODEL_NAME,
                temperature=settings.LLM_TEMPERATURE,
                num_predict=settings.LLM_MAX_TOKENS,
            )
            logger.info(f"LLM loaded via Ollama: {settings.LLM_MODEL_NAME}")
            return _llm_instance
        except Exception as e:
            logger.warning(f"Ollama not available: {e}")

    # GGUF / llama.cpp
    if settings.LLM_MODEL_PATH and settings.LLM_MODEL_PATH.endswith(".gguf"):
        from langchain_community.llms import LlamaCpp
        _llm_instance = LlamaCpp(
            model_path=settings.LLM_MODEL_PATH,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
            n_ctx=settings.LLM_CONTEXT_WINDOW,
            n_gpu_layers=settings.LLM_N_GPU_LAYERS,
            verbose=False,
            streaming=True,
        )
        logger.info(f"LLM loaded via llama.cpp: {settings.LLM_MODEL_PATH}")
        return _llm_instance

    # HuggingFace Transformers (fallback)
    from langchain_huggingface import HuggingFacePipeline
    from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
    import torch
    tokenizer = AutoTokenizer.from_pretrained(settings.LLM_MODEL_NAME)
    model = AutoModelForCausalLM.from_pretrained(
        settings.LLM_MODEL_NAME,
        torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
        device_map="auto",
    )
    pipe = pipeline(
        "text-generation",
        model=model,
        tokenizer=tokenizer,
        max_new_tokens=settings.LLM_MAX_TOKENS,
        temperature=settings.LLM_TEMPERATURE,
    )
    _llm_instance = HuggingFacePipeline(pipeline=pipe)
    logger.info(f"LLM loaded via HuggingFace: {settings.LLM_MODEL_NAME}")
    return _llm_instance


# /no_think tells deepseek-r1 to skip chain-of-thought reasoning (much faster)
RAG_PROMPT_TEMPLATE = """/no_think
You are NovaAI, a helpful and concise enterprise assistant.
Answer based on the context below. If context lacks info, say so briefly.

Context:
{context}

History:
{chat_history}

User: {question}
Assistant:"""

DIRECT_PROMPT_TEMPLATE = """/no_think
You are NovaAI, a helpful and concise enterprise assistant.

History:
{chat_history}

User: {question}
Assistant:"""


class LLMEngine:
    def __init__(self):
        self.llm = get_llm()

    def _format_history(self, history: List[Dict]) -> str:
        if not history:
            return "No previous conversation."
        lines = []
        for msg in history[-10:]:  # Last 10 messages
            role = "Human" if msg["role"] == "user" else "Assistant"
            lines.append(f"{role}: {msg['content']}")
        return "\n".join(lines)

    def chat(self, question: str, history: List[Dict] = None,
             use_knowledge_base: bool = True,
             session_id: str = None) -> Dict[str, Any]:
        history = history or []
        chat_history = self._format_history(history)
        sources = []

        if use_knowledge_base:
            from apps.embeddings.service import EmbeddingService
            embedding_service = EmbeddingService()
            try:
                results = embedding_service.search(question, n_results=5)
                if results:
                    context = "\n\n".join([
                        f"[Source: {r['metadata'].get('document_title', 'Unknown')}, "
                        f"Page {r['metadata'].get('page_number', '?')}]\n{r['content']}"
                        for r in results
                    ])
                    sources = [
                        {
                            "document": r["metadata"].get("document_title"),
                            "page": r["metadata"].get("page_number"),
                            "score": round(r["score"], 3),
                            "excerpt": r["content"][:200],
                        }
                        for r in results
                    ]
                    prompt = RAG_PROMPT_TEMPLATE.format(
                        context=context,
                        chat_history=chat_history,
                        question=question,
                    )
                else:
                    prompt = DIRECT_PROMPT_TEMPLATE.format(
                        chat_history=chat_history,
                        question=question,
                    )
            except Exception as e:
                logger.warning(f"Vector search failed, falling back to direct LLM: {e}")
                prompt = DIRECT_PROMPT_TEMPLATE.format(
                    chat_history=chat_history,
                    question=question,
                )
        else:
            prompt = DIRECT_PROMPT_TEMPLATE.format(
                chat_history=chat_history,
                question=question,
            )

        response = self.llm.invoke(prompt)
        answer = response if isinstance(response, str) else response.content

        return {
            "answer": answer.strip(),
            "sources": sources,
            "tokens": len(prompt.split()) + len(answer.split()),
        }

    def stream_chat(self, question: str, history: List[Dict] = None,
                    use_knowledge_base: bool = True) -> Generator[str, None, None]:
        history = history or []
        chat_history = self._format_history(history)
        prompt = DIRECT_PROMPT_TEMPLATE.format(chat_history=chat_history, question=question)

        if use_knowledge_base:
            from apps.embeddings.service import EmbeddingService
            try:
                results = EmbeddingService().search(question, n_results=5)
                if results:
                    context = "\n\n".join([
                        f"[Source: {r['metadata'].get('document_title', 'Unknown')}, "
                        f"Page {r['metadata'].get('page_number', '?')}]\n{r['content']}"
                        for r in results
                    ])
                    prompt = RAG_PROMPT_TEMPLATE.format(
                        context=context,
                        chat_history=chat_history,
                        question=question,
                    )
            except Exception as e:
                logger.warning(f"Vector search failed in stream_chat: {e}")

        for chunk in self.llm.stream(prompt):
            yield chunk if isinstance(chunk, str) else chunk.content

    def summarize(self, text: str) -> str:
        prompt = f"Summarize the following text concisely:\n\n{text}\n\nSummary:"
        response = self.llm.invoke(prompt)
        return (response if isinstance(response, str) else response.content).strip()

    def translate(self, text: str, target_language: str) -> str:
        prompt = f"Translate the following text to {target_language}:\n\n{text}\n\nTranslation:"
        response = self.llm.invoke(prompt)
        return (response if isinstance(response, str) else response.content).strip()

    def explain(self, text: str) -> str:
        prompt = f"Explain the following in simple terms:\n\n{text}\n\nExplanation:"
        response = self.llm.invoke(prompt)
        return (response if isinstance(response, str) else response.content).strip()

    def rewrite(self, text: str, style: str = "professional") -> str:
        prompt = f"Rewrite the following text in a {style} style:\n\n{text}\n\nRewritten:"
        response = self.llm.invoke(prompt)
        return (response if isinstance(response, str) else response.content).strip()
