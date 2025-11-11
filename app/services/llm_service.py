"""LLM service for generating answers using local Ollama models."""
from typing import List
import asyncio
import re
import requests
from app.config import settings
from app.models.document import RetrievedContext


class LLMService:
    """Service for interacting with local LLM via Ollama."""
    
    def __init__(self):
        """Initialize Ollama client."""
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model
    
    def check_availability(self) -> bool:
        """
        Check if Ollama service is available and model is accessible.
        
        Returns:
            True if Ollama is available, False otherwise
        """
        try:
            # Try to list models to verify connection
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except Exception:
            return False
    
    def preload_model(self) -> bool:
        """
        Preload the model to avoid slow first query.
        This sends a minimal prompt to load the model into memory.
        
        Returns:
            True if preload successful, False otherwise
        """
        try:
            print(f"🔄 Preloading model '{self.model}'...")
            payload = {
                "model": self.model,
                "prompt": "Hello",
                "stream": False,
                "options": {
                    "num_predict": 5
                }
            }
            
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=120  # First load can be slow
            )
            
            if response.status_code == 200:
                print(f"✅ Model '{self.model}' preloaded successfully")
                return True
            else:
                print(f"⚠️  Failed to preload model: HTTP {response.status_code}")
                return False
        except requests.exceptions.Timeout:
            print(f"⚠️  Model preload timed out (this is normal for large models)")
            return False
        except Exception as e:
            print(f"⚠️  Model preload failed: {str(e)[:100]}")
            return False
    
    def _format_context(self, contexts: List[RetrievedContext]) -> str:
        """
        Format retrieved contexts into a coherent string for the LLM.
        
        Args:
            contexts: List of retrieved context chunks
            
        Returns:
            Formatted context string
        """
        if not contexts:
            return "No relevant context found."
        
        formatted_parts = []
        for idx, ctx in enumerate(contexts, 1):
            formatted_parts.append(
                f"[Context {idx} - Page {ctx.page_number}]:\n{ctx.text}"
            )
        
        return "\n\n".join(formatted_parts)
    
    def _truncate_context(self, context: str, max_length: int = 4000) -> str:
        """Limit context length to keep prompts compact."""
        if len(context) <= max_length:
            return context
        return f"{context[:max_length]}\n[Context truncated for brevity]"

    def _build_prompt(self, question: str, context: str) -> str:
        """
        Build a prompt for the LLM with context and question.
        
        Args:
            question: User's question
            context: Formatted context from documents
            
        Returns:
            Complete prompt string
        """
        prompt = f"""System: You are a precise assistant for analysing PDF document excerpts such as resumes or reports. Assume the provided context is relevant unless it explicitly states otherwise. Crafts answers in 1-2 sentences, prioritising the most relevant facts. Always ground your reply in the context and avoid speculation. Only state that information is missing if absolutely no relevant detail appears in the context.

Context snippets (use the key details, ignore noise):
{context}

User question: {question}

Assistant (max 2 sentences, cite the most relevant role, achievement, or fact):"""
        
        return prompt

    def _fallback_answer(self, question: str, contexts: List[RetrievedContext]) -> str:
        """Generate a deterministic fallback summary when the LLM refuses."""
        if not contexts:
            return "I couldn't find an answer in the available context."

        merged_text = " ".join(ctx.text for ctx in contexts)
        sentences = re.split(r"(?<=[.!?])\s+", merged_text.strip())
        meaningful = [s.strip() for s in sentences if len(s.strip()) > 20]
        if not meaningful:
            return merged_text[:200].strip()

        summary = " ".join(meaningful[:2])
        if len(summary) > 300:
            summary = summary[:300].rsplit(' ', 1)[0] + "..."
        return f"Based on the documents: {summary}"

    def _invoke_ollama(self, prompt: str, options: dict, timeout: float) -> dict:
        """Invoke Ollama generate endpoint and return the parsed JSON."""
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": options
        }
        response = requests.post(
            f"{self.base_url}/api/generate",
            json=payload,
            timeout=(10, timeout)
        )
        if response.status_code != 200:
            try:
                return {"error": response.json().get("error", f"HTTP {response.status_code}")}
            except Exception:
                return {"error": f"HTTP {response.status_code}"}
        return response.json()
    
    async def generate_answer(
        self,
        question: str,
        contexts: List[RetrievedContext]
    ) -> str:
        """
        Generate an answer to the question using retrieved contexts.
        
        Args:
            question: User's question
            contexts: List of relevant context chunks
            
        Returns:
            Generated answer string
            
        Raises:
            Exception: If LLM generation fails
        """
        try:
            # Format context
            formatted_context = self._format_context(contexts)
            truncated_context = self._truncate_context(formatted_context)
            prompt = self._build_prompt(question, truncated_context)

            primary_options = {
                "temperature": 0.2,
                "num_predict": 160,
                "top_k": 40,
                "top_p": 0.9
            }

            try:
                result = await asyncio.to_thread(
                    self._invoke_ollama,
                    prompt,
                    primary_options,
                    150
                )
            except requests.exceptions.Timeout:
                # Retry once with tighter generation limits to salvage an answer
                fallback_options = {
                    "temperature": 0.2,
                    "num_predict": 90,
                    "top_k": 30,
                    "top_p": 0.85
                }
                try:
                    result = await asyncio.to_thread(
                        self._invoke_ollama,
                        prompt,
                        fallback_options,
                        220
                    )
                except requests.exceptions.Timeout:
                    return (
                        "The request timed out even after a retry. Please try a simpler question, "
                        "reduce the number of matching chunks (top_k), or switch to a smaller/faster model."
                    )

            if error_msg := result.get("error"):
                if 'unmarshal' in error_msg.lower() or 'backendmemory' in error_msg.lower():
                    return (
                        "There's a compatibility issue with the current Ollama model. Update Ollama or"
                        " try a different model like 'gemma:2b'."
                    )
                return f"Ollama error: {error_msg[:120]}"

            answer = result.get('response', '').strip()
            if answer and "couldn't find" not in answer.lower():
                return answer

            return self._fallback_answer(question, contexts)
            
        except requests.exceptions.Timeout:
            return (
                "The request timed out while contacting Ollama. Please verify the server is responsive "
                "and consider using a faster model or lowering top_k."
            )
        except requests.exceptions.ConnectionError:
            return f"Cannot connect to Ollama at {self.base_url}. Please ensure Ollama is running with: 'ollama serve'"
        except Exception as e:
            error_msg = str(e)
            if 'unmarshal' in error_msg.lower():
                return "Model compatibility issue detected. Please update Ollama or try a different model."
            return f"Error generating answer: {error_msg[:150]}. Please check Ollama status."
    
    async def stream_answer(
        self,
        question: str,
        contexts: List[RetrievedContext]
    ):
        """
        Generate an answer with streaming support (for future enhancement).
        
        Args:
            question: User's question
            contexts: List of relevant context chunks
            
        Yields:
            Chunks of the generated answer
        """
        try:
            formatted_context = self._format_context(contexts)
            prompt = self._build_prompt(question, formatted_context)
            
            stream = self.client.generate(
                model=self.model,
                prompt=prompt,
                stream=True,
                options={
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "max_tokens": 500,
                }
            )
            
            for chunk in stream:
                if 'response' in chunk:
                    yield chunk['response']
                    
        except Exception as e:
            raise Exception(f"Failed to stream answer: {str(e)}")
