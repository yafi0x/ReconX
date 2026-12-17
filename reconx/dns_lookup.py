"""DNS record lookups for supported record types."""

import dns.exception
import dns.resolver


RECORD_TYPES = ("A", "AAAA", "MX", "NS", "TXT")


class DNSLookupError(RuntimeError):
    """Raised when DNS lookup cannot be completed."""


def lookup_dns_records(domain: str, timeout: float = 5) -> dict[str, list[str]]:
    """Return supported DNS records for a domain.

    Each DNS query is limited by the timeout argument. Missing record types
    are represented by empty lists. Resolver failures raise DNSLookupError.
    """
    resolver = dns.resolver.Resolver()
    results: dict[str, list[str]] = {}

    for record_type in RECORD_TYPES:
        try:
            answer = resolver.resolve(
                domain,
                record_type,
                lifetime=timeout,
                raise_on_no_answer=False,
            )
            records = []
            if answer.rrset is not None:
                for record in answer:
                    if record_type == "MX":
                        value = (
                            f"{record.preference} "
                            f"{record.exchange.to_text(omit_final_dot=True)}"
                        )
                    elif record_type == "NS":
                        value = record.target.to_text(omit_final_dot=True)
                    else:
                        value = record.to_text()
                    records.append(value)
            results[record_type] = records
        except dns.resolver.NoAnswer:
            results[record_type] = []
        except dns.resolver.NXDOMAIN:
            results[record_type] = []
        except dns.resolver.LifetimeTimeout as error:
            raise DNSLookupError(
                f"{record_type} lookup timed out after {timeout} seconds."
            ) from error
        except (dns.resolver.NoNameservers, dns.exception.DNSException) as error:
            raise DNSLookupError(
                f"{record_type} lookup failed: {error}"
            ) from error

    return results
