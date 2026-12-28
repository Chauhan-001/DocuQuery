import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

print("API Key Exists:", bool(api_key))
print("API Key Prefix:", api_key[:4] if api_key else "None")
print("API Key Length:", len(api_key) if api_key else 0)

client = Groq(api_key=api_key)

try:
    models = client.models.list()
    print("GROQ CONNECTION SUCCESSFUL")
except Exception as e:
    print("GROQ CONNECTION FAILED:", type(e).__name__)
    print("Error:", str(e))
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
