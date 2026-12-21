from app.ingest import build_chunks, chunk_text, split_sections


def test_split_sections_uses_headings():
    text = "# Title\n\n## Alpha\nfirst body\n\n## Beta\nsecond body"
    assert split_sections(text) == [("Alpha", "first body"), ("Beta", "second body")]


def test_chunk_text_respects_max_and_overlaps():
    text = " ".join(f"Sentence number {i}." for i in range(80))
    chunks = chunk_text(text, max_chars=200, overlap=40)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)


def test_build_chunks_keeps_source_and_section():
    chunks = build_chunks([("a.md", "## Rules\nBe kind.")])
    assert chunks[0].source == "a.md" and chunks[0].section == "Rules"
