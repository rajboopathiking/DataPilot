
import pytest

from services.chunking.cleaner import clean_text
from services.chunking.chunker import chunk_text
from services.chunking_service import process_document_text


def test_clean_text_normalizes_whitespace():
    result = clean_text("  Hello   world.  \r\n\r\n  Second line.  ")

    assert result == "Hello world.\n\nSecond line."


def test_clean_text_removes_null_bytes():
    result = clean_text("Hello\x00World")

    assert result == "HelloWorld"


def test_empty_text_returns_no_chunks():
    assert chunk_text("") == []
    assert process_document_text("   ") == []


def test_chunk_text_splits_long_text():
    text = "This is a sentence. " * 100

    chunks = chunk_text(
        text,
        chunk_size=200,
        chunk_overlap=30,
    )

    assert len(chunks) > 1
    assert all(chunk.text for chunk in chunks)
    assert all(chunk.char_count == len(chunk.text) for chunk in chunks)


def test_chunk_indexes_are_sequential():
    text = "Paragraph one.\n\n" + ("Paragraph two. " * 50)

    chunks = chunk_text(text, chunk_size=100, chunk_overlap=20)

    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))


def test_chunk_offsets_match_original_text():
    text = "First paragraph. " * 20

    chunks = chunk_text(text, chunk_size=100, chunk_overlap=20)

    for chunk in chunks:
        assert text[chunk.start_char:chunk.end_char].strip() == chunk.text


def test_invalid_chunk_configuration():
    with pytest.raises(ValueError):
        chunk_text("Some text", chunk_size=0)

    with pytest.raises(ValueError):
        chunk_text("Some text", chunk_size=100, chunk_overlap=100)


def test_chunks_preserve_overlap_content():
    text = " ".join(f"word{i}" for i in range(100))

    chunks = chunk_text(
        text,
        chunk_size=100,
        chunk_overlap=20,
    )

    assert len(chunks) > 1

    # At least some content should be shared between adjacent chunks.
    assert any(
        set(chunks[i].text.split()) & set(chunks[i + 1].text.split())
        for i in range(len(chunks) - 1)
    )
