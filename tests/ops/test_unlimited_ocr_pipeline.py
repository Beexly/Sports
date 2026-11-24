from __future__ import annotations

import json
from pathlib import Path
from scripts.ops.unlimited_ocr_corpus_pipeline import (
    REPO_ROOT,
    build_unlimited_ocr2_payload,
    call_rustedbytes_unlimited_ocr_server,
    call_umi_ocr_server,
    detect_active_ocr_backend,
    extract_pdf_equations,
    extract_sports_chart_with_minicpm_v,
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


class _DummyResp:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self) -> dict:
        return self._payload


def test_detect_active_ocr_backend_priority(monkeypatch):
    monkeypatch.setattr("scripts.ops.unlimited_ocr_corpus_pipeline.shutil.which", lambda _: None)
    assert detect_active_ocr_backend({}) == "pymupdf_deterministic"
    assert detect_active_ocr_backend({"MINICPM_V_URL": "http://127.0.0.1:8080"}) == "minicpm_v"
    assert detect_active_ocr_backend({"UMI_OCR_URL": "http://127.0.0.1:1224", "MINICPM_V_URL": "x"}) == "umi_ocr"
    assert detect_active_ocr_backend({"MINERU_API_URL": "http://127.0.0.1:9000", "UMI_OCR_URL": "x"}) == "mineru"
    assert detect_active_ocr_backend({"UNLIMITED_OCR_URL": "http://sglang", "MINERU_API_URL": "x"}) == "baidu_sglang_unlimited_ocr"
    assert detect_active_ocr_backend({"UNLIMITED_OCR_SERVER_URL": "http://rust", "UNLIMITED_OCR_URL": "x"}) == "rustedbytes_unlimited_ocr_server"


def test_rustedbytes_umi_and_minicpm_v_clients(tmp_path: Path, monkeypatch):
    sample = tmp_path / "chart.png"
    sample.write_bytes(b"\x89PNG\r\n\x1a\n")

    seen_headers = []

    def fake_get(url: str, headers=None, timeout=10):
        seen_headers.append(headers or {})
        if url.endswith("/ready"):
            return _DummyResp(200, {"ready": True})
        if url.endswith("/v1/jobs/job-42"):
            return _DummyResp(200, {"id": "job-42", "status": "succeeded", "result": {"markdown": "y = a + b*x"}})
        raise AssertionError(f"Unexpected GET {url}")

    def fake_post(url: str, **kwargs):
        if url.endswith("/v1/infer"):
            seen_headers.append(kwargs.get("headers") or {})
            return _DummyResp(200, {"id": "job-42"})
        if url.endswith("/api/ocr"):
            return _DummyResp(200, {"code": 100, "data": [{"text": "EPA/Play +0.18"}, {"text": "PROE +4.2%"}]})
        if url.endswith("/v1/chat/completions"):
            return _DummyResp(200, {"choices": [{"message": {"content": '{"team": "WAS", "cpoe": 0.04}'}}]})
        raise AssertionError(f"Unexpected POST {url}")

    monkeypatch.setattr("scripts.ops.unlimited_ocr_corpus_pipeline.requests.get", fake_get)
    monkeypatch.setattr("scripts.ops.unlimited_ocr_corpus_pipeline.requests.post", fake_post)

    rb_out = call_rustedbytes_unlimited_ocr_server(sample, "http://127.0.0.1:3000", api_key="secret-k", poll_interval=0.0)
    assert rb_out == "y = a + b*x"
    assert any(h.get("x-api-key") == "secret-k" for h in seen_headers)

    umi_out = call_umi_ocr_server(sample, "http://127.0.0.1:1224")
    assert umi_out == "EPA/Play +0.18\nPROE +4.2%"

    vlm_out = extract_sports_chart_with_minicpm_v(sample, "http://127.0.0.1:11434")
    assert vlm_out is not None
    assert vlm_out["backend"] == "minicpm_v"
    assert '"WAS"' in vlm_out["raw_content"]
