import unicodedata
import re

def clean_text(text : str):
    if not text:
        return ""

    text = unicodedata.normalize("NFKC",text)

    text = "".join(
        char for char in text
        if char == "\n" or char == "\t" or not unicodedata.category(char).startswith("C")
    )

    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove trailing whitespace from each line.
    lines = [line.strip() for line in text.split("\n")]

    # Collapse repeated spaces and tabs within each line.
    lines = [
        re.sub(r"[ \t]+", " ", line)
        for line in lines
    ]

    # Keep paragraph separation, but avoid excessive blank lines.
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()