import os
import hashlib
from dotenv import load_dotenv

if os.getenv("DOCUQUERY_ENV") != "production":
    load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").strip().lower()

if LLM_PROVIDER == "gemini":
    import google.generativeai as genai

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing")

    fingerprint = hashlib.sha256(api_key.encode()).hexdigest()[:12]
    print("Gemini key fingerprint:", fingerprint)
    genai.configure(api_key=api_key)
    MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    _model = genai.GenerativeModel(MODEL_NAME)

    def generate_answer(prompt: str) -> str:
        response = _model.generate_content(prompt)
        answer = getattr(response, "text", None) or ""
        if not answer:
            raise RuntimeError("Gemini returned an empty response")
        return answer.strip()

elif LLM_PROVIDER == "groq":
    from groq import Groq

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing")

    fingerprint = hashlib.sha256(api_key.encode()).hexdigest()[:12]
    print("Groq key fingerprint:", fingerprint)
    client = Groq(api_key=api_key)
    MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    def generate_answer(prompt: str) -> str:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=500,
        )
        answer = response.choices[0].message.content
        if not answer:
            raise RuntimeError("Groq returned an empty response")
        return answer.strip()

else:
    raise RuntimeError(f"Unsupported LLM_PROVIDER: {LLM_PROVIDER}")

print("Environment:", os.getenv("DOCUQUERY_ENV"))
print("LLM provider:", LLM_PROVIDER)
print("Model:", MODEL_NAME)
