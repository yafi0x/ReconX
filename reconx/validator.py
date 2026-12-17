import ipaddress
import re


def validate_target(target: str) -> tuple[bool, str]:

    if not isinstance(target, str):
        return False, "Target must be a string."

    target = target.strip().rstrip(".")

    if not target:
        return False, "Target cannot be empty."

    if len(target) > 253:
        return False, "Target is too long."

    # Validate IP addresses
    try:
        address = ipaddress.ip_address(target)
        return True, str(address)
    except ValueError:
        pass

    # Reject malformed IPv4 addresses
    if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", target):
        return False, "Invalid IPv4 address."

    # Reject URLs and unsupported formats
    if any(char in target for char in "/\\:@?#"):
        return False, "Enter a domain or IP, not a URL."

    # Convert internationalized domains
    try:
        target = target.encode("idna").decode("ascii").lower()
    except UnicodeError:
        return False, "Invalid domain name."

    # Domain validation
    pattern = re.compile(
        r"^(?=.{1,253}$)"
        r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)"
        r"(?:\.(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?))*$"
    )

    if not pattern.fullmatch(target):
        return False, "Invalid domain format."

    if "." not in target and target != "localhost":
        return False, "Enter a fully qualified domain name."

    return True, target
