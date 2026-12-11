import json
import re
from pathlib import Path


def clean_page_text(text: str) -> str:
    """Clean text by removing excessive whitespace, hyphenated line breaks,

    and control characters.
    """
    if not text:
        return ""

    # 1. Rejoin words split across line breaks by hyphens (e.g., "infor-\nmation" -> "information")
    cleaned = re.sub(r"(\b[A-Za-z]+)-\s*\n\s*([A-Za-z]+\b)", r"\1\2", text)

    # 2. Normalize multiple newlines and spaces
    cleaned = re.sub(r"\r\n|\r", "\n", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

    return cleaned.strip()


def chunk_document(pages, chunk_size=700, chunk_overlap=100):
    """Splits a list of page objects into overlapping text chunks with metadata.

    Args:
        pages: List of dicts, each with 'page_number' and 'text'.
        chunk_size: Target maximum word count per chunk.
        chunk_overlap: Number of overlapping words between consecutive chunks.

    Returns:
        List of chunk dicts: [{'chunk_id': int, 'page_start': int, 'page_end':
        int, 'text': str, 'word_count': int}]
    """
    chunks = []
    current_words = []
    current_pages = []
    chunk_counter = 1

    for page in pages:
        p_num = page["page_number"]
        clean_text = clean_page_text(page["text"])
        words = clean_text.split()

        if not words:
            continue

        for word in words:
            current_words.append(word)
            current_pages.append(p_num)

            # Once the word window hits chunk_size, emit a chunk
            if len(current_words) >= chunk_size:
                chunk_text = " ".join(current_words)
                chunks.append(
                    {
                        "chunk_id": chunk_counter,
                        "page_start": current_pages[0],
                        "page_end": current_pages[-1],
                        "text": chunk_text,
                        "word_count": len(current_words),
                    }
                )
                chunk_counter += 1

                # Slide the window forward retaining chunk_overlap words
                current_words = current_words[-chunk_overlap:]
                current_pages = current_pages[-chunk_overlap:]

    # Capture any remaining text as the final chunk
    if current_words:
        chunk_text = " ".join(current_words)
        chunks.append(
            {
                "chunk_id": chunk_counter,
                "page_start": current_pages[0],
                "page_end": current_pages[-1],
                "text": chunk_text,
                "word_count": len(current_words),
            }
        )

    return chunks

# Alias so both names work seamlessly across imports
split_pages_into_chunks = chunk_document

if __name__ == "__main__":
    input_file = Path("dataset/extracted_pages.json")
    output_file = Path("dataset/document_chunks.json")

    if not input_file.exists():
        raise FileNotFoundError(
            f"Extraction dataset not found at {input_file}. Run pdf_loader.py first."
        )

    print(f"Loading extracted pages from '{input_file}'...")
    with open(input_file, "r", encoding="utf-8") as f:
        pages = json.load(f)

    print(f"Generating chunks (Target: 700 words, Overlap: 100 words)...")
    chunks = chunk_document(pages, chunk_size=700, chunk_overlap=100)

    print(f"\nGenerated {len(chunks)} chunks across {len(pages)} pages.")

    # Save to disk
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    print(f"Chunks saved to '{output_file}'.")

    # Preview Chunk #1
    if chunks:
        print("\n=== SAMPLE CHUNK #1 PREVIEW ===")
        print(f"Chunk ID   : {chunks[0]['chunk_id']}")
        print(
            f"Pages      : {chunks[0]['page_start']} to {chunks[0]['page_end']}"
        )
        print(f"Word Count : {chunks[0]['word_count']}")
        print("Text Sample:\n", chunks[0]["text"][:400], "...")