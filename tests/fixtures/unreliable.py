"""Sample unreliable code for testing ailint REL rules."""

# ruff: noqa

from openai import OpenAI

client = OpenAI(api_key="test")

# REL001: No try/except around API call
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Hello"}],
)


# REL002: No retry logic
def fetch_response(prompt):
    return client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
    )


# REL003: No timeout
response2 = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Hello"}],
)


# REL004: API calls in loop without rate limiting
items = ["a", "b", "c"]
for item in items:
    result = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": item}],
    )

# REL005: No max_tokens
response3 = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Write a long essay"}],
)
