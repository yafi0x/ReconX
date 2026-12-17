import json

from reconx.reporting import save_html_report


def test_save_html_report_creates_readable_companion_file(tmp_path):
    report = {
        "tool": "ReconX",
        "module": "DNS lookup",
        "target": "example.com",
        "generated_at": "2026-12-17T00:00:00+00:00",
        "records": {"A": ["192.0.2.1"]},
    }
    json_path = tmp_path / "example-dns.json"
    html_path = save_html_report(report, json_path)
    assert html_path == tmp_path / "example-dns.html"
    content = html_path.read_text(encoding="utf-8")
    assert "<!doctype html>" in content
    assert "DNS lookup" in content
    assert "example.com" in content
    assert "192.0.2.1" in content
    assert "<table" in content
    assert "Records" in content


def test_save_html_report_escapes_untrusted_content(tmp_path):
    report = {"module": "<script>alert(1)</script>", "target": "example.com"}
    path = save_html_report(report, tmp_path / "report.json")
    content = path.read_text(encoding="utf-8")
    assert "<script>" not in content
    assert "&lt;script&gt;" in content


def test_html_report_does_not_modify_json_file(tmp_path):
    report = {"module": "TLS certificate inspection", "target": "example.com"}
    json_path = tmp_path / "report.json"
    json_path.write_text(json.dumps(report), encoding="utf-8")
    save_html_report(report, json_path)
    assert json.loads(json_path.read_text(encoding="utf-8")) == report


def test_technology_results_render_as_a_table(tmp_path):
    report = {
        "module": "Web technology fingerprinting",
        "target": "example.com",
        "technology_fingerprint": {
            "status_code": 200,
            "technologies": [
                {
                    "name": "cloudflare",
                    "category": "Server",
                    "confidence": "Medium",
                    "evidence": ["Server: cloudflare"],
                }
            ],
            "note": "Fingerprinting is heuristic.",
        },
    }
    path = save_html_report(report, tmp_path / "tech.json")
    content = path.read_text(encoding="utf-8")
    assert "Cloudflare" not in content  # Preserve the source's original casing.
    assert "cloudflare" in content
    assert "Technology Fingerprint" in content
    assert "Confidence" in content
    assert "Medium" in content
    assert "Server: cloudflare" in content
    assert "Fingerprinting is heuristic." in content
    assert "<pre>" not in content


def test_nested_untrusted_values_are_escaped(tmp_path):
    report = {
        "module": "DNS lookup",
        "target": "example.com",
        "records": {"TXT": ["<script>alert(1)</script>"]},
    }
    path = save_html_report(report, tmp_path / "dns.json")
    content = path.read_text(encoding="utf-8")
    assert "<script>" not in content
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in content
