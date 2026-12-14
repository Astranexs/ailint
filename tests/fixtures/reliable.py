"""Sample reliable code for testing ailint - good reliability practices."""

# ruff: noqa

import time

import tenacity
from openai import OpenAI

client = OpenAI()


# Good: Error handling, retry, timeout, rate limiting, max_tokens
@tenacity.retry(stop=tenacity.stop_after_attempt(3))
def reliable_call(prompt):
    try:
        return client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            timeout=30,
        )
    except Exception:
        raise


# Good: Rate limiting in loop
items = ["a", "b", "c"]
for item in items:
    try:
        result = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": item}],
            max_tokens=100,
            timeout=15,
        )
        time.sleep(0.5)
    except Exception as e:
        print(f"Error: {e}")
