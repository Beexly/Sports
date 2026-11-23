from __future__ import annotations

import json
from pathlib import Path
from scripts.ops.unlimited_ocr_corpus_pipeline import (
    REPO_ROOT,
    build_unlimited_ocr2_payload,
    extract_pdf_equations,
    run_corpus_ocr_sweep,
)


def test_unlimited_ocr2_payload_matches_spec():
    # Verify exact <PAGE><image> framing & SGLang custom_params
    tmp = Path(__file__)
    payload = build_unlimited_ocr2_payload([str(tmp), str(tmp)], tokens_per_page=8000)
    assert payload["model"] == "Unlimited-OCR-2"
    assert payload["custom_params"]["ngram_size"] == 35
    assert payload["custom_params"]["page_token_id"] == 128827
    text_block = payload["messages"][0]["content"][-1]["text"]
    assert text_block.count("<PAGE><image>") == 2


def test_extract_2004_06963v3_and_verify_registry_sweep():
    pdf = Path(r"C:\Users\Garrett\Downloads\2004.06963v3.pdf")
    if pdf.is_file():
        doc = extract_pdf_equations(pdf)
        assert doc["pages"] == 26
        assert doc["equations_extracted_count"] >= 4

    matrix_path = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    assert matrix["total_equations"] >= 6000
    assert not any(str(e.get("id", "")).startswith("EQ-EXP-") for e in matrix["equations"])
