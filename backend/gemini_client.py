import google.generativeai as genai
from typing import List, Dict, Tuple


class GeminiClient:
    """Handle batched requests to Gemini API"""

    def __init__(self, api_key: str):
        """Initialize Gemini client with API key"""
        genai.configure(api_key=api_key)

        # Stable working model
        self.model = genai.GenerativeModel("gemini-pro")

    @staticmethod
    def prepare_prompts(question: str, chunks: List[str]) -> List[str]:
        """Prepare prompts for Gemini"""

        context = "\n\n".join(
            [f"[CHUNK {i}]:\n{chunk}" for i, chunk in enumerate(chunks)]
        )

        main_prompt = f"""
You are a helpful assistant.

Answer ONLY using the provided text chunks.
If answer is missing, say so.

CONTEXT_CHUNKS:
{context}

USER QUESTION:
{question}

Provide a clear answer with chunk references.
"""

        return [main_prompt]

    def batch_generate(self, prompts: List[str]) -> Tuple[str, int, Dict]:
        """Call Gemini API"""

        try:
            response = self.model.generate_content(prompts[0])

            # Safe token handling
            usage = getattr(response, "usage_metadata", None)

            prompt_tokens = getattr(
                usage, "prompt_character_count", 0
            ) if usage else 0

            candidate_tokens = getattr(
                usage, "candidates_character_count", 0
            ) if usage else 0

            token_usage = {
                "prompt_tokens": prompt_tokens,
                "candidates_tokens": candidate_tokens,
                "total_tokens": prompt_tokens + candidate_tokens,
            }

            # SAFE response extraction
            answer_text = ""

            if hasattr(response, "text") and response.text:
                answer_text = response.text
            elif hasattr(response, "candidates") and response.candidates:
                try:
                    answer_text = response.candidates[0].content.parts[0].text
                except:
                    answer_text = "Answer generated but could not parse."
            else:
                answer_text = "No answer generated."

            return answer_text, len(prompts), token_usage

        except Exception as e:
            raise Exception(f"Error calling Gemini API: {str(e)}")

    def answer_question(
        self, question: str, chunks: List[str]
    ) -> Tuple[str, int, Dict]:
        prompts = self.prepare_prompts(question, chunks)
        return self.batch_generate(prompts)
