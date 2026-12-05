import os

from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

from app.prompts import SYSTEM_PROMPT


# Project Configuration
BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GROQ_API_KEY")

if not API_KEY:
    raise ValueError("GROQ_API_KEY not found in .env file!")


# Groq Configuration
MODEL_NAME = "openai/gpt-oss-120b"

client = Groq(
    api_key=API_KEY,
    timeout=60.0,
    max_retries=2
)


class GeminiService:

    def __init__(self):

        self.model = MODEL_NAME

    def generate_response(self, question, context):

        if not question.strip():
            raise ValueError("User question cannot be empty!")

        if not context.strip():
            raise ValueError("Retrieved context cannot be empty!")

        prompt = f"""
You are answering a user's career-related question.

Use the following retrieved Knowledge Base context
to formulate your answer.

IMPORTANT:
- Base factual recommendations on the provided context.
- Do not invent information that is not supported by it.
- If information is missing, clearly say so.
- Never present fictional job descriptions as real vacancies.
- Include relevant source IDs when explaining recommendations.
- Answer in the same language used by the user.

RETRIEVED CONTEXT:

{context}


USER QUESTION:

{question}


Provide a clear, helpful, and well-structured answer.
"""

        response = client.chat.completions.create(
            model=self.model,

            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            temperature=0.3,
            max_completion_tokens=1200
        )

        answer = response.choices[0].message.content

        if not answer:
            raise RuntimeError(
                "Groq returned an empty response."
            )

        return answer.strip()