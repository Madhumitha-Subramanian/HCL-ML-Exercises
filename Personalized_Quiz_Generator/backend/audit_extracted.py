import json

with open("dataset/extracted_pages.json", "r", encoding="utf-8") as f:
    pages = json.load(f)

print(f"Total pages loaded from cache: {len(pages)}")

# 1. Check for any leftover shifted corruption tokens
corrupt_tokens = ["JNQPSU", "QBOEBT", "MBNCEB", "QSJOU", "TLMFBSO"]
corrupted_pages = [p["page_number"] for p in pages if any(tok in p["text"] for tok in corrupt_tokens)]
print(f"Pages with leftover shifted tokens: {corrupted_pages}")

# 2. Check for empty or very short pages (<30 chars)
short_pages = [p["page_number"] for p in pages if len(p["text"].strip()) < 30]
print(f"Pages with text < 30 characters: {short_pages}")

# 3. Inspect Page 17 (the complex mixed code block page)
p17 = next(p for p in pages if p["page_number"] == 17)
print("\n=== PAGE 17 TEXT AUDIT ===")
print("Method:", p17["extraction_method"])
print("Reason:", p17["detection_reason"])
print("\n--- Text Snippet ---")
print(p17["text"][:500])