import os
from groq import Groq

key = os.getenv("GROQ_API_KEY", "").strip()

client = Groq(api_key=key)

response = client.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[
        {"role": "user", "content": "Reply with OK"}
    ],
    max_tokens=10
)

print(response.choices[0].message.content)