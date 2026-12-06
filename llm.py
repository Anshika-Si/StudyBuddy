"""LLM helper: calls the model, parses JSON, validates it, retries on failure."""
import json
import os
import time

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # reads LLM_API_KEY, LLM_BASE_URL, LLM_MODEL from .env
MAX_ATTEMPTS = 3


class LLMError(Exception):
    """Raised when we cannot get valid output after all retries."""


def _client():
    key = os.getenv("LLM_API_KEY")
    if not key:
        raise LLMError("No LLM_API_KEY found. Copy .env.example to .env and add your key.")
    return OpenAI(base_url=os.getenv("LLM_BASE_URL"), api_key=key,timeout=30, max_retries=0)


def call_llm(prompt):
    """Send one prompt to the LLM and return its raw text reply."""
    resp = _client().chat.completions.create(
        model=os.getenv("LLM_MODEL"),
        temperature=0.3,
        messages=[
            {"role": "system", "content": "You reply with valid JSON only. No prose, no markdown."},
            {"role": "user", "content": prompt},
        ],
    )
    return resp.choices[0].message.content or ""


def strip_fences(text):
    """Remove ```json ... ``` wrappers that models often add."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        text = text.rstrip()
        if text.endswith("```"):
            text = text[:-3]
    return text.strip()


def ask_json(prompt, validate_fn):
    """Ask the LLM for JSON, validate it, retry up to MAX_ATTEMPTS, else raise LLMError.

    validate_fn(data) must return cleaned data or raise ValueError("reason").
    """
    last_error = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        full_prompt = prompt
        if last_error:  # tell the model what was wrong last time
            full_prompt += (f"\n\nYour previous reply was invalid because: {last_error}. "
                            "Return corrected JSON only.")
        try:
            if st.session_state.get("simulate_bad"):
                raw = '{"broken": '  # demo mode: deliberately malformed output
            else:
                raw = call_llm(full_prompt)
            data = json.loads(strip_fences(raw))
            result = validate_fn(data)
            print(f"[llm] attempt {attempt}: OK")
            return result
        except json.JSONDecodeError as e:  # must come before ValueError (it is a subclass)
            last_error = f"not valid JSON ({e.msg})"
        except ValueError as e:  # our validator rejected it
            last_error = str(e)
        except LLMError:  # missing key: retrying won't help
            raise
        except Exception as e:  # API problems: rate limit, network, bad model name
            last_error = f"API error: {e}"
            time.sleep(2)  # small back-off for rate limits
        print(f"[llm] attempt {attempt} failed: {last_error}")
    raise LLMError(f"The AI returned unusable output after {MAX_ATTEMPTS} tries "
                   f"({last_error}). Please try again.")