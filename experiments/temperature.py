"""Experimento P6: ¿la temperatura 0 da siempre la misma respuesta?

Envía el mismo prompt N veces con temperatura 0 y cuenta cuántas respuestas distintas salen.
Uso: uv run python experiments/temperature.py
"""
import os
from collections import Counter

from dotenv import load_dotenv
from openai import OpenAI

N = 10
PROMPTS = {
    "corta": "¿Cuál es la capital de Francia? Responde con una sola palabra.",
    "larga": "Explica en cinco frases qué es la logística inversa y por qué le importa a una tienda online.",
}

load_dotenv()
client = OpenAI(api_key=os.environ["LLM_API_KEY"], base_url=os.environ["LLM_BASE_URL"])

for name, prompt in PROMPTS.items():
    answers = []
    for _ in range(N):
        response = client.chat.completions.create(
            model=os.environ["GENERATION_MODEL"],
            temperature=0,
            messages=[{"role": "user", "content": prompt}],
        )
        answers.append((response.choices[0].message.content or "").strip())

    counts = Counter(answers)
    print(f"\nPrompt {name}: {len(counts)} respuestas distintas en {N} llamadas")
    for i, (text, times) in enumerate(counts.most_common(), start=1):
        print(f"\n  Versión {i} ({times} veces):\n  {text[:300]}")