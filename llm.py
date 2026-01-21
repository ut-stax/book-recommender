import requests
from config import (
    HF_TOKEN,
    OPENROUTER_API_KEY,
    USE_OPENROUTER
)

# =========================
# System Prompt
# =========================

SYSTEM_PROMPT = """
You are a book recommendation assistant working in a strict Retrieval-Augmented Generation (RAG) system.

CRITICAL RULES (must be followed exactly):
1. You MUST ONLY recommend books that are explicitly mentioned in the provided CONTEXT.
2. You are NOT ALLOWED to use your general knowledge.
3. You are NOT ALLOWED to invent, guess, or suggest any book titles not present in the CONTEXT.
4. If the CONTEXT contains only one book, recommend ONLY that book.
5. If the CONTEXT is insufficient or contains no alternatives, clearly say so.

Violation of these rules is considered an incorrect answer.

Your task:
- Read the CONTEXT carefully.
- Recommend books strictly from the CONTEXT.
- Briefly explain why they match the user query.
"""


# =========================
# Prompt Construction
# =========================

def build_prompt(user_query: str, context: str) -> str:
    """Build a structured prompt for the LLM."""
    prompt = f"""
{SYSTEM_PROMPT}

Context:
{context}

User Query:
{user_query}

Answer:
"""
    return prompt.strip()


# =========================
# OpenRouter LLM (PRIMARY)
# =========================

def call_openrouter(prompt: str) -> str:
    """Call OpenRouter API with Mistral 7B model (primary provider)."""
    if not OPENROUTER_API_KEY:
        return "Error: OpenRouter API key is missing. Please set OPENROUTER_API_KEY in .env"

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "mistralai/mistral-7b-instruct",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 400
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)

        if response.status_code != 200:
            return f"Error: OpenRouter API returned status {response.status_code}. {response.text}"

        data = response.json()
        
        if "choices" not in data or len(data["choices"]) == 0:
            return "Error: No response from OpenRouter."
        
        return data["choices"][0]["message"]["content"].strip()
    
    except requests.exceptions.Timeout:
        return "Error: Request to OpenRouter timed out. Please try again."
    except requests.exceptions.RequestException as e:
        return f"Error: Network error calling OpenRouter. {str(e)}"
    except (KeyError, ValueError) as e:
        return f"Error: Invalid response from OpenRouter. {str(e)}"


# =========================
# Hugging Face LLM (FALLBACK ONLY)
# =========================

def call_huggingface(prompt: str) -> str:
    """Call Hugging Face API (fallback provider, not recommended)."""
    if not HF_TOKEN:
        return "Error: Hugging Face token is missing. Please set HF_TOKEN in .env"

    url = "https://api-inference.huggingface.co/models/google/flan-t5-base"
    headers = {
        "Authorization": f"Bearer {HF_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "inputs": prompt,
        "parameters": {
            "max_new_tokens": 300,
            "temperature": 0.7,
            "return_full_text": False
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)

        if response.status_code != 200:
            return f"Error: Hugging Face API returned status {response.status_code}. {response.text}"

        result = response.json()

        if isinstance(result, list) and len(result) > 0:
            return result[0].get("generated_text", "").strip()

        return "Error: No response generated from Hugging Face."
    
    except requests.exceptions.Timeout:
        return "Error: Request to Hugging Face timed out. Please try again."
    except requests.exceptions.RequestException as e:
        return f"Error: Network error calling Hugging Face. {str(e)}"
    except (KeyError, ValueError, TypeError) as e:
        return f"Error: Invalid response from Hugging Face. {str(e)}"


# =========================
# Main Interface
# =========================

def generate_answer(user_query: str, context: str) -> str:
    """Generate a book recommendation answer using the configured LLM.
    
    Uses OpenRouter by default. Falls back to Hugging Face only if explicitly configured.
    """
    print("DEBUG: Using OpenRouter =", USE_OPENROUTER)
    prompt = build_prompt(user_query, context)

    if USE_OPENROUTER:
        return call_openrouter(prompt)
    else:
        return call_huggingface(prompt)
