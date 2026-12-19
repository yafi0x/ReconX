import json
import sys
from unittest.mock import Mock

import pytest

from reconx import main as main_module


@pytest.fixture
def cli_dependencies(monkeypatch, tmp_path):
    """Replace side effects so CLI tests stay isolated and deterministic."""
    logger = Mock()

    monkeypatch.setattr(main_module, "display_banner", Mock())
    monkeypatch.setattr(main_module.console, "print", Mock())
    monkeypatch.setattr(main_module, "setup_logger", Mock(return_value=logger))
    monkeypatch.setattr(
        main_module,
        "load_config",
        Mock(
            return_value={
                "version": "1.0.0",
                "timeout": 5,
                "max_threads": 10,
                "output_dir": str(tmp_path),
            }
        ),
    )
    return logger


def test_main_succeeds_with_valid_domain(monkeypatch, cli_dependencies):
    monkeypatch.setattr(sys, "argv", ["reconx", "--target", "example.com"])

    result = main_module.main()

    assert result == 0
    main_module.load_config.assert_called_once()
    cli_dependencies.info.assert_any_call("ReconX initialized successfully")
    cli_dependencies.info.assert_any_call(
        "Target validated: %s", "example.com"
    )


def test_main_succeeds_with_valid_ip(monkeypatch, cli_dependencies):
    monkeypatch.setattr(sys, "argv", ["reconx", "-t", "192.168.1.1"])

    result = main_module.main()

    assert result == 0
    cli_dependencies.info.assert_any_call(
        "Target validated: %s", "192.168.1.1"
    )


def test_main_returns_error_for_invalid_target(
    monkeypatch, cli_dependencies
):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "https://example.com"]
    )

    result = main_module.main()

    assert result == 1
    cli_dependencies.warning.assert_called_once_with(
        "Invalid target supplied"
    )


def test_main_returns_error_when_configuration_fails(
    monkeypatch, cli_dependencies
):
    main_module.load_config.side_effect = RuntimeError("invalid settings")
    monkeypatch.setattr(sys, "argv", ["reconx", "--target", "example.com"])

    result = main_module.main()

    assert result == 1
    cli_dependencies.exception.assert_called_once_with(
        "Configuration loading failed"
    )


def test_main_requires_target_argument(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["reconx"])

    with pytest.raises(SystemExit) as exc_info:
        main_module.main()

    assert exc_info.value.code == 2


def test_main_help_displays_usage(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["reconx", "--help"])

    with pytest.raises(SystemExit) as exc_info:
        main_module.main()

    captured = capsys.readouterr()
    assert exc_info.value.code == 0
    assert "usage:" in captured.out.lower()
    assert "--target" in captured.out



def test_main_runs_dns_lookup_for_domain(monkeypatch, cli_dependencies):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "example.com", "--dns"]
    )
    lookup = Mock(return_value={"A": ["192.0.2.1"], "AAAA": [], "MX": [], "NS": [], "TXT": []})
    monkeypatch.setattr(main_module, "lookup_dns_records", lookup)

    result = main_module.main()

    assert result == 0
    lookup.assert_called_once_with("example.com", timeout=5)
    report_path = main_module.Path(main_module.load_config.return_value["output_dir"]) / "example.com-dns.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["tool"] == "ReconX"
    assert report["module"] == "DNS lookup"
    assert report["target"] == "example.com"
    assert report["records"]["A"] == ["192.0.2.1"]


def test_main_rejects_ip_for_dns_lookup(monkeypatch, cli_dependencies):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "192.0.2.1", "--dns"]
    )
    lookup = Mock()
    monkeypatch.setattr(main_module, "lookup_dns_records", lookup)

    result = main_module.main()

    assert result == 1
    lookup.assert_not_called()


def test_main_returns_error_when_dns_lookup_fails(
    monkeypatch, cli_dependencies
):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "example.com", "--dns"]
    )
    lookup = Mock(side_effect=main_module.DNSLookupError("resolver timed out"))
    monkeypatch.setattr(main_module, "lookup_dns_records", lookup)

    result = main_module.main()

    assert result == 1


def test_main_saves_dns_report_to_custom_output_path(
    monkeypatch, cli_dependencies, tmp_path
):
    output_path = tmp_path / "custom" / "dns-report.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "reconx", "--target", "example.com", "--dns",
            "--output", str(output_path),
        ],
    )
    monkeypatch.setattr(
        main_module,
        "lookup_dns_records",
        Mock(return_value={"A": ["192.0.2.1"], "AAAA": [], "MX": [], "NS": [], "TXT": []}),
    )

    result = main_module.main()

    assert result == 0
    assert output_path.exists()
    assert json.loads(output_path.read_text(encoding="utf-8"))["target"] == "example.com"



def test_main_returns_error_when_dns_json_report_cannot_be_saved(
    monkeypatch, cli_dependencies, tmp_path
):
    blocked_parent = tmp_path / "not-a-directory"
    blocked_parent.write_text("occupied", encoding="utf-8")
    output_path = blocked_parent / "dns-report.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "reconx", "--target", "example.com", "--dns",
            "--output", str(output_path),
        ],
    )
    monkeypatch.setattr(
        main_module,
        "lookup_dns_records",
        Mock(return_value={"A": [], "AAAA": [], "MX": [], "NS": [], "TXT": []}),
    )

    result = main_module.main()

    assert result == 1
    cli_dependencies.error.assert_called_once()


def test_main_runs_whois_lookup_for_domain(monkeypatch, cli_dependencies):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "example.com", "--whois"]
    )
    lookup = Mock(return_value={"domain_name": "EXAMPLE.COM", "registrar": "Example"})
    monkeypatch.setattr(main_module, "lookup_whois", lookup)

    result = main_module.main()

    assert result == 0
    lookup.assert_called_once_with("example.com", timeout=5)
    report_path = main_module.Path(main_module.load_config.return_value["output_dir"]) / "example.com-whois.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["module"] == "WHOIS lookup"
    assert report["whois"]["registrar"] == "Example"


def test_main_rejects_ip_for_whois_lookup(monkeypatch, cli_dependencies):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "192.0.2.1", "--whois"]
    )
    lookup = Mock()
    monkeypatch.setattr(main_module, "lookup_whois", lookup)

    result = main_module.main()

    assert result == 1
    lookup.assert_not_called()


def test_main_returns_error_when_whois_lookup_fails(
    monkeypatch, cli_dependencies
):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "example.com", "--whois"]
    )
    lookup = Mock(side_effect=main_module.WHOISLookupError("query failed"))
    monkeypatch.setattr(main_module, "lookup_whois", lookup)

    result = main_module.main()

    assert result == 1



def test_main_runs_passive_subdomain_discovery(monkeypatch, cli_dependencies):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "example.com", "--subdomains"]
    )
    lookup = Mock(return_value=["www.example.com", "mail.example.com"])
    monkeypatch.setattr(main_module, "discover_subdomains", lookup)

    result = main_module.main()

    assert result == 0
    lookup.assert_called_once_with("example.com", timeout=5)
    report_path = main_module.Path(main_module.load_config.return_value["output_dir"]) / "example.com-subdomains.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["module"] == "Passive subdomain discovery"
    assert report["source"] == "crt.sh and SSLMate Cert Spotter (Certificate Transparency)"
    assert report["subdomains"] == ["www.example.com", "mail.example.com"]


def test_main_rejects_ip_for_subdomain_discovery(monkeypatch, cli_dependencies):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "192.0.2.1", "--subdomains"]
    )
    lookup = Mock()
    monkeypatch.setattr(main_module, "discover_subdomains", lookup)

    result = main_module.main()

    assert result == 1
    lookup.assert_not_called()


def test_main_warns_and_saves_report_when_ct_provider_is_unavailable(
    monkeypatch, cli_dependencies
):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "example.com", "--subdomains"]
    )
    lookup = Mock(side_effect=main_module.SubdomainDiscoveryError("HTTP Error 502"))
    monkeypatch.setattr(main_module, "discover_subdomains", lookup)

    result = main_module.main()

    assert result == 0
    report_path = main_module.Path(main_module.load_config.return_value["output_dir"]) / "example.com-subdomains.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["subdomains"] == []
    assert report["warning"] == "HTTP Error 502"
    cli_dependencies.warning.assert_called_once()

def test_main_runs_tls_inspection(monkeypatch, cli_dependencies):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "example.com", "--tls"]
    )
    lookup = Mock(return_value={"host": "example.com", "is_expired": False})
    monkeypatch.setattr(main_module, "inspect_tls_certificate", lookup)

    result = main_module.main()

    assert result == 0
    lookup.assert_called_once_with("example.com", timeout=5)
    report_path = main_module.Path(main_module.load_config.return_value["output_dir"]) / "example.com-tls.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["module"] == "TLS certificate inspection"
    assert report["tls"]["is_expired"] is False


def test_main_returns_error_when_tls_inspection_fails(
    monkeypatch, cli_dependencies
):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "example.com", "--tls"]
    )
    lookup = Mock(side_effect=main_module.TLSInspectionError("connection failed"))
    monkeypatch.setattr(main_module, "inspect_tls_certificate", lookup)

    result = main_module.main()

    assert result == 1


def test_main_runs_http_security_header_inspection(monkeypatch, cli_dependencies):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "example.com", "--http-headers"]
    )
    results = {
        "host": "example.com",
        "status_code": 200,
        "headers_present": 2,
        "headers_missing": 7,
        "headers": {},
    }
    lookup = Mock(return_value=results)
    monkeypatch.setattr(main_module, "inspect_http_security_headers", lookup)

    result = main_module.main()

    assert result == 0
    lookup.assert_called_once_with("example.com", timeout=5)
    report_path = main_module.Path(main_module.load_config.return_value["output_dir"]) / "example.com-http-headers.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["module"] == "HTTP security header analysis"
    assert report["http_security_headers"]["status_code"] == 200


def test_main_returns_error_when_http_header_inspection_fails(
    monkeypatch, cli_dependencies
):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "example.com", "--http-headers"]
    )
    lookup = Mock(
        side_effect=main_module.HTTPSecurityHeadersError("connection failed")
    )
    monkeypatch.setattr(main_module, "inspect_http_security_headers", lookup)

    result = main_module.main()

    assert result == 1



def test_main_runs_technology_fingerprinting(monkeypatch, cli_dependencies):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "example.com", "--tech"]
    )
    results = {
        "host": "example.com",
        "status_code": 200,
        "final_url": "https://example.com/",
        "technologies": [
            {
                "name": "WordPress",
                "category": "CMS",
                "confidence": "Medium",
                "evidence": ["Matched response signature: wp-content/"],
            }
        ],
    }
    lookup = Mock(return_value=results)
    monkeypatch.setattr(main_module, "fingerprint_web_technologies", lookup)

    result = main_module.main()

    assert result == 0
    lookup.assert_called_once_with("example.com", timeout=5)
    report_path = (
        main_module.Path(main_module.load_config.return_value["output_dir"])
        / "example.com-tech.json"
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["module"] == "Web technology fingerprinting"
    assert report["technology_fingerprint"]["technologies"][0]["name"] == "WordPress"


def test_main_returns_error_when_technology_fingerprinting_fails(
    monkeypatch, cli_dependencies
):
    monkeypatch.setattr(
        sys, "argv", ["reconx", "--target", "example.com", "--tech"]
    )
    lookup = Mock(
        side_effect=main_module.TechnologyFingerprintError("connection failed")
    )
    monkeypatch.setattr(main_module, "fingerprint_web_technologies", lookup)

    result = main_module.main()

    assert result == 1
