from schemas.chunk import DocumentChunk

def _find_split_position(
        text : str,
        start : int,
        target_end : int,
        hard_end : int
):
    if hard_end > len(text):
        return len(text)
    search_text = text[start:hard_end]
    target_relative = target_end - start
    boundary_patterns = [
        "\n\n",
        "\n",
        ". ",
        "? ",
        "! ",
        "; ",
        " ",
    ]
    for boundary in boundary_patterns:
        position = search_text.rfind(
            boundary,
            0,
            target_relative+1
        )
        if position > 0:
            return start + position + len(boundary)
    return hard_end

def chunk_text(
    text: str,
    chunk_size: int = 1200,
    chunk_overlap: int = 200,
) -> list[DocumentChunk]:
    """
    Split cleaned text into overlapping chunks.

    Character-based settings are a starting point.
    They are not equivalent to model token limits.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if chunk_overlap < 0:
        raise ValueError("chunk_overlap cannot be negative.")

    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size.")

    if not text or not text.strip():
        return []

    chunks = []
    start = 0
    chunk_index = 0
    text_length = len(text)

    while start < text_length:
        hard_end = min(start + chunk_size, text_length)

        if hard_end == text_length:
            end = text_length
        else:
            target_end = hard_end
            end = _find_split_position(
                text=text,
                start=start,
                target_end=target_end,
                hard_end=hard_end,
            )

        chunk_content = text[start:end].strip()

        if chunk_content:
            # Adjust offsets to exclude whitespace removed by strip().
            leading_whitespace = len(text[start:end]) - len(text[start:end].lstrip())
            trailing_whitespace = len(text[start:end]) - len(text[start:end].rstrip())

            actual_start = start + leading_whitespace
            actual_end = end - trailing_whitespace

            chunks.append(
                DocumentChunk(
                    chunk_index=chunk_index,
                    text=chunk_content,
                    start_char=actual_start,
                    end_char=actual_end,
                    char_count=len(chunk_content),
                )
            )
            chunk_index += 1

        if end >= text_length:
            break

        # Move forward while retaining overlap.
        next_start = max(start + 1, end - chunk_overlap)

        # Avoid starting the next chunk in the middle of a word.
        while (
            next_start < end
            and text[next_start].isalnum()
            and text[next_start - 1].isalnum()
        ):
            next_start += 1

        start = next_start

    return chunks
