import pdfplumber
from brain.llm import chat


def read_pdf_text(path: str, max_pages: int = 15) -> str:
    text_chunks = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages[:max_pages]:
            text_chunks.append(page.extract_text() or "")
    return "\n".join(text_chunks)


def summarize_pdf(path: str) -> str:
    text = read_pdf_text(path)
    if not text.strip():
        return "I couldn't extract any text from that PDF — it might be a scanned image."
    prompt = (
        "Summarize the key points of this document in 5-8 short bullet points, "
        "suitable for reading aloud:\n\n" + text[:8000]
    )
    return chat(prompt)
