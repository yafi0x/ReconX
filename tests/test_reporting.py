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
