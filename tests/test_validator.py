
import pytest

from reconx.validator import validate_target


@pytest.mark.parametrize(
    "target",
    [
        "example.com",
        "google.com",
        "192.168.1.1",
        "127.0.0.1",
        "localhost",
        "example.org"
    ]
)
def test_valid_targets(target):
    valid, result = validate_target(target)

    assert valid is True
    assert result


@pytest.mark.parametrize(
    "target",
    [
        "",
        "invalid target",
        "https://example.com",
        "example..com",
        "-invalid.com",
        "example.com/path",
        "999.999.999.999"
    ]
)
def test_invalid_targets(target):
    valid, result = validate_target(target)

    assert valid is False
    assert result


def test_domain_normalization():
    valid, result = validate_target("EXAMPLE.COM")

    assert valid is True
    assert result == "example.com"

