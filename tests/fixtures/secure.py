"""Sample secure code for testing ailint - should produce no violations."""

# ruff: noqa

import os

from openai import OpenAI

# Good: API key from environment
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])


# Good: Input sanitized before use
def sanitize(text):
    return text.strip()[:1000]


user_input = sanitize(input("Enter query: "))

# Good: Proper error handling, timeout, and system message
try:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": user_input},
        ],
        max_tokens=500,
        timeout=30,
    )
    output = response.choices[0].message.content
    # Good: Output validated before use
    if output and len(output) < 10000:
        print(output)
except Exception as e:
    print(f"API error: {e}")
