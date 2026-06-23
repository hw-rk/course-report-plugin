from pathlib import Path
import re

total = 0
for path in sorted(Path("chapters").glob("*.md")):
    text = path.read_text(encoding="utf-8")
    cn_chars = len(re.findall(r"[一-鿿]", text))
    total += cn_chars
    print(f"{path}: {cn_chars} Chinese characters")

print(f"Total Chinese characters: {total}")
