import os
import hashlib
from dotenv import load_dotenv
from groq import Groq

load_dotenv(override=False)

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise RuntimeError("GROQ_API_KEY missing")

print("KEY EXISTS:", bool(api_key))
print("KEY PREFIX VALID:", api_key.startswith("gsk_"))
print("KEY LENGTH:", len(api_key))
print("HAS WHITESPACE:", api_key != api_key.strip())

# Compare fingerprints without printing the secret
fingerprint = hashlib.sha256(api_key.encode()).hexdigest()[:12]
print("KEY FINGERPRINT:", fingerprint)

client = Groq(api_key=api_key)

try:
    client.models.list()
    print("GROQ AUTHENTICATION SUCCESS")
except Exception as e:
    print("GROQ AUTHENTICATION FAILED:", type(e).__name__)
    print("ERROR:", str(e))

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
