"""Sample insecure code for testing ailint SEC rules."""

# ruff: noqa

import openai
from openai import OpenAI

# SEC001: Hardcoded API keys
api_key = "sk-abc123def456ghi789jkl012mno345pqr678"
openai.api_key = "sk-abc123def456ghi789jkl012mno345pqr678"
client = OpenAI(api_key="sk-proj-abc123def456ghi789jkl012mno345pqr678xyz")

# SEC002: User input directly in prompts
user_input = input("Enter your query: ")
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": f"Answer this: {user_input}"}],
)

# SEC003: API response used in exec without validation
result = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Write Python code"}],
)
exec(result.choices[0].message.content)

# SEC004: API key in f-string
api_key = "sk-abc123def456ghi789jkl012mno345pqr678"
print(f"Using key: {api_key}")
url = "https://api.example.com?key={}".format(api_key)

# SEC005: Sensitive data in prompt
response2 = client.chat.completions.create(
    model="gpt-4o",
    messages=[
        {"role": "user", "content": "Process this email: user@example.com and SSN: 123-45-6789"}
    ],
)
