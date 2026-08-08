import os
# FIX: Corrected the import path to use the official google.genai namespace
from google import genai
from google.genai import types

DEPTH_INSTRUCTIONS = {
    "Quick Scan": "Find only the top 3 actual errors/bugs in the code. Nothing else.",
    "Standard Review": (
        "Find all actual bugs, logic errors, and security issues that are really "
        "present in this exact code. Do not include style opinions or general tips."
    ),
    "Deep Audit": (
        "Find every actual bug, logic error, and security issue in this exact code, "
        "with line references. Do not include style opinions or general tips."
    ),
}

def format_error(e: Exception) -> str:
    """
    Convert a raw (often very long) exception into a short, point-to-point
    message with a plain-English explanation, instead of dumping the full
    stack trace / SDK error object to the user.
    """
    raw = str(e)
    lower = raw.lower()

    if "api key not valid" in lower or "invalid api key" in lower or "api_key_invalid" in lower:
        return "🔑 Invalid API key. Please check the GEMINI_API_KEY value in your .env file."
    if "quota" in lower or "rate limit" in lower or "429" in lower or "resource_exhausted" in lower:
        return "⏳ Rate limit / quota exceeded. Please wait a moment and try again."
    if "permission" in lower or "403" in lower or "permission_denied" in lower:
        return "🚫 Permission denied. Your API key may not have access to this model."
    if "not found" in lower or "404" in lower:
        return "❓ Model not found. Please check the model name is correct and available for your key."
    if "timeout" in lower or "timed out" in lower or "deadline exceeded" in lower:
        return "⌛ Request timed out. The AI service took too long to respond — try again."
    if "connection" in lower or "network" in lower or "failed to resolve" in lower:
        return "🌐 Network error. Could not reach the AI service — check your internet connection."
    if "safety" in lower or "blocked" in lower:
        return "🛑 The response was blocked by content-safety filters. Try again with different input."

    # Fallback: take just the first line and cap its length so it stays short.
    first_line = raw.strip().splitlines()[0] if raw.strip() else "Unknown error."
    if len(first_line) > 160:
        first_line = first_line[:157] + "..."
    return f"⚠️ {first_line}"


def analyze_code(code: str, language: str, depth: str, api_key: str) -> str:
    """
    Send code to Google Gemini using the modern google-genai SDK 
    and return a clean markdown-formatted review.
    """
    # Initialize the modern Google GenAI Client
    client = genai.Client(api_key=api_key)
    
    depth_instruction = DEPTH_INSTRUCTIONS.get(depth, DEPTH_INSTRUCTIONS["Standard Review"])

    # Strict system instruction structure blocking variables/keys from generating
    system_prompt = (
        "You are CodeSense, a precise code error detector. "
        "You ONLY report actual bugs/errors that are really present in the exact code given — "
        "syntax errors, logic errors, runtime errors, and real security issues. "
        "Do NOT invent issues that aren't there. Do NOT include style opinions, best-practice "
        "tips, general suggestions, a summary section, or a score. "
        "Your output must be in clean, short Markdown: one heading per error "
        "(🐛 BUG or 🔒 SECURITY), a 1-2 sentence plain-English explanation, the problem line(s), "
        "and a short corrected snippet. If the code has no real errors, say exactly that in one "
        "line and nothing more.\n\n"
        "CRITICAL SECURITY SAFETY RULE: Do NOT under any circumstances output, print, display, "
        "or write mock placeholders for credential strings, configuration keys, or environment settings "
        "(such as 'AIzaSy...', 'sk-ant...', 'GEMINI_API_KEY=...') anywhere within your generated response. "
        "Do not simulate variable declarations for API keys inside test cases."
    )

    user_prompt = (
        f"Please review the following {language} code and report ONLY the actual errors/bugs "
        f"present in it.\n\n"
        f"**Review Depth:** {depth}\n"
        f"**Instruction:** {depth_instruction}\n\n"
        f"```{language.lower()}\n"
        f"{code}\n"
        f"```\n\n"
        f"For each real error found, give:\n"
        f"- A short heading with the type (🐛 BUG / 🔒 SECURITY)\n"
        f"- A brief (1-2 sentence) plain-English explanation of the actual problem\n"
        f"- The problematic line(s)\n"
        f"- A short corrected code snippet\n\n"
        f"Do NOT add a summary, a score, style comments, or general tips. "
        f"If there are no real errors, just say so in one short line."
    )

    # Call the modern api architecture endpoints via gemini-2.5-flash
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
            ),
        )
    except Exception as e:
        # Re-raise as a short, point-to-point message. The original
        # exception is kept as the cause (available via __cause__ / repr)
        # in case detailed debugging is ever needed.
        raise RuntimeError(format_error(e)) from e

    if not getattr(response, "text", None):
        raise RuntimeError("⚠️ The AI returned an empty response. Please try again.")

    return response.text