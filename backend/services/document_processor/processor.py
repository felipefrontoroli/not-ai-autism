"""[EN] Turns files into canonical blocks entirely in memory. [PT] Converte arquivos em blocos canônicos só na memória."""
import io
import uuid
from docx import Document
from pypdf import PdfReader


# [EN] Extracts text and returns doc and block IDs; the source is never saved by this code.
# [PT] Extrai o texto e retorna IDs de documento e bloco; este código nunca salva o original.
def extract(filename, data):
    kind = filename.lower().rsplit(".", 1)[-1]
    if kind == "txt":
        text = data.decode("utf-8-sig")
    elif kind == "docx":
        text = "\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
    elif kind == "pdf":
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
    else:
        raise ValueError("Unsupported file type")
    return {"doc_id": uuid.uuid4().hex,
            "blocks": [{"block_id": str(i), "text": line} for i, line in enumerate(text.splitlines()) if line.strip()]}
