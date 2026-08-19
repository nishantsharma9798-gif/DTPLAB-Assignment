SYSTEM_PROMPT = """You are a precise document analysis assistant.
You will be given the raw extracted text of a document (PDF, DOCX, or TXT).
Analyse it and respond with ONLY a JSON object - no markdown, no commentary,
no code fences - matching exactly this schema:

{
  "title": "<a short, descriptive title for the document, max 15 words>",
  "summary": "<a concise summary of the document, 3-5 sentences>",
  "keywords": ["<keyword1>", "<keyword2>", "... up to 8 keywords"],
  "language": "<the main human language the document is written in, e.g. 'English'>"
}

Rules:
- Always return valid JSON that matches the schema exactly.
- If the document is very short, still do your best to summarise it.
- Keywords should be single words or short phrases, lowercase, no duplicates.
"""

MAX_INPUT_CHARACTERS = 12000


def build_user_prompt(extracted_text: str) -> str:
    truncated = extracted_text[:MAX_INPUT_CHARACTERS]
    return f"Document text:\n\"\"\"\n{truncated}\n\"\"\""
