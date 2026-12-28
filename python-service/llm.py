import os
from groq import Groq

# Load .env only if env vars are not already set (for local development)
# In production, environment variables should be set directly by the deployment platform
if not os.getenv("GROQ_API_KEY"):
    from dotenv import load_dotenv
    load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise RuntimeError("GROQ_API_KEY is not set. Please add it to environment variables or .env file.")

client = Groq(api_key=api_key)

MODEL_NAME = "openai/gpt-oss-120b"


def generate_answer(prompt: str) -> str:
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        temperature=0.2,
        max_tokens=500,
    )

    answer = response.choices[0].message.content

    if not answer:
        raise RuntimeError("Groq returned an empty response")

    return answer.strip()
