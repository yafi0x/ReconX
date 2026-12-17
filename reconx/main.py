import argparse
import ipaddress
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from reconx.validator import validate_target
from reconx.config import load_config
from reconx.logger import setup_logger
from reconx.dns_lookup import DNSLookupError, lookup_dns_records
from reconx.whois_lookup import WHOISLookupError, lookup_whois
from reconx.subdomain_discovery import (
    SubdomainDiscoveryError, discover_subdomains,
)
from reconx.tls_inspection import TLSInspectionError, inspect_tls_certificate
from reconx.reporting import save_html_report
from reconx.http_headers import HTTPSecurityHeadersError, inspect_http_security_headers


console = Console()


def display_banner():
    banner = r"""
 ____                      __  __
|  _ \ ___  ___ ___  _ __  \ \/ /
| |_) / _ \/ __/ _ \| '_ \  \  /
|  _ <  __/ (_| (_) | | | | /  \
|_| \_\___|\___\___/|_| |_|/_/\_\

       RECONNAISSANCE TOOLKIT
    """

    console.print(
        Panel(
            banner,
            title="[bold cyan]ReconX[/bold cyan]",
            subtitle="[green]Foundation v1.0.0[/green]",
            border_style="cyan"
        )
    )


def display_status(target, config):
    table = Table(title="ReconX Configuration")

    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Target", target)
    table.add_row("Version", config["version"])
    table.add_row("Timeout", str(config["timeout"]))
    table.add_row("Max threads", str(config["max_threads"]))
    table.add_row("Output directory", config["output_dir"])

    console.print(table)


def display_dns_results(results):
    table = Table(title="DNS Records")

    table.add_column("Record Type", style="cyan")
    table.add_column("Value", style="green")

    found_records = False
    for record_type, records in results.items():
        if records:
            found_records = True
            for record in records:
                table.add_row(record_type, record)

    if found_records:
        console.print(table)
    else:
        console.print("[yellow]No DNS records found for this target.[/yellow]")


def main():
    parser = argparse.ArgumentParser(
        prog="reconx",
        description="ReconX - Modular reconnaissance toolkit"
    )

    parser.add_argument(
        "-t",
        "--target",
        required=True,
        help="Domain or IP address you are authorized to assess."
    )

    parser.add_argument(
        "--output",
        help="Custom path for the JSON results file (use with one lookup module).",
    )

    lookup_group = parser.add_mutually_exclusive_group()
    lookup_group.add_argument(
        "--dns",
        action="store_true",
        help="Look up A, AAAA, MX, NS, and TXT records for the target domain.",
    )
    lookup_group.add_argument(
        "--subdomains",
        action="store_true",
        help="Discover subdomains from public Certificate Transparency logs (passive).",
    )
    lookup_group.add_argument(
        "--tls",
        action="store_true",
        help="Inspect the TLS certificate on the target host (port 443).",
    )
    lookup_group.add_argument(
        "--http-headers",
        action="store_true",
        help="Inspect common HTTP security headers returned by the target's HTTPS endpoint.",
    )
    lookup_group.add_argument(
        "--whois",
        action="store_true",
        help="Retrieve WHOIS registration information for the target domain.",
    )

    args = parser.parse_args()

    display_banner()

    logger = setup_logger()

    try:
        config = load_config()
    except RuntimeError as error:
        console.print(
            f"[bold red]Configuration error:[/bold red] {error}"
        )
        logger.exception("Configuration loading failed")
        return 1

    valid, result = validate_target(args.target)

    if not valid:
        console.print(
            f"[bold red]Invalid target:[/bold red] {result}"
        )
        logger.warning("Invalid target supplied")
        return 1

    target = result

    console.print(
        Panel(
            f"[green]Target accepted:[/green] {target}\n"
            "[yellow]No scanning has been performed yet.[/yellow]",
            title="Validation successful",
            border_style="green"
        )
    )

    display_status(target, config)

    if args.dns:
        try:
            ipaddress.ip_address(target)
        except ValueError:
            pass
        else:
            console.print(
                "[bold red]DNS lookup requires a domain name, not an IP address.[/bold red]"
            )
            return 1

        try:
            dns_results = lookup_dns_records(target, timeout=config["timeout"])
        except DNSLookupError as error:
            console.print(f"[bold red]DNS lookup failed:[/bold red] {error}")
            logger.error("DNS lookup failed: %s", error)
            return 1

        display_dns_results(dns_results)

        output_path = Path(args.output) if args.output else (
            Path(config["output_dir"]) / f"{target}-dns.json"
        )
        report = {
            "tool": "ReconX",
            "module": "DNS lookup",
            "target": target,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "records": dns_results,
        }

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with output_path.open("w", encoding="utf-8") as report_file:
                json.dump(report, report_file, indent=4)
                report_file.write("\n")
        except OSError as error:
            console.print(
                f"[bold red]Could not save JSON report:[/bold red] {error}"
            )
            logger.error("Could not save JSON report: %s", error)
            return 1

        console.print(f"[green]JSON report saved:[/green] {output_path}")
        try:
            html_path = save_html_report(report, output_path)
        except OSError as error:
            console.print(f"[bold red]Could not save HTML report:[/bold red] {error}")
            logger.error("Could not save HTML report: %s", error)
            return 1
        console.print(f"[green]HTML report saved:[/green] {html_path}")
        logger.info("DNS lookup completed for %s", target)


    if args.subdomains:
        try:
            ipaddress.ip_address(target)
        except ValueError:
            pass
        else:
            console.print(
                "[bold red]Subdomain discovery requires a domain name, not an IP address.[/bold red]"
            )
            return 1

        try:
            subdomains = discover_subdomains(target, timeout=config["timeout"])
        except SubdomainDiscoveryError as error:
            console.print(
                f"[bold red]Subdomain discovery failed:[/bold red] {error}"
            )
            logger.error("Subdomain discovery failed: %s", error)
            return 1

        table = Table(title="Passive Subdomain Discovery (Certificate Transparency)")
        table.add_column("Subdomain", style="green")
        if subdomains:
            for subdomain in subdomains:
                table.add_row(subdomain)
        else:
            table.add_row("[yellow]No subdomains found[/yellow]")
        console.print(table)

        output_path = Path(args.output) if args.output else (
            Path(config["output_dir"]) / f"{target}-subdomains.json"
        )
        report = {
            "tool": "ReconX",
            "module": "Passive subdomain discovery",
            "source": "crt.sh (Certificate Transparency)",
            "target": target,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "subdomains": subdomains,
        }
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with output_path.open("w", encoding="utf-8") as report_file:
                json.dump(report, report_file, indent=4, ensure_ascii=False)
                report_file.write("\n")
        except OSError as error:
            console.print(
                f"[bold red]Could not save JSON report:[/bold red] {error}"
            )
            logger.error("Could not save JSON report: %s", error)
            return 1

        console.print(f"[green]JSON report saved:[/green] {output_path}")
        try:
            html_path = save_html_report(report, output_path)
        except OSError as error:
            console.print(f"[bold red]Could not save HTML report:[/bold red] {error}")
            logger.error("Could not save HTML report: %s", error)
            return 1
        console.print(f"[green]HTML report saved:[/green] {html_path}")
        logger.info("Passive subdomain discovery completed for %s", target)


    if args.tls:
        try:
            tls_results = inspect_tls_certificate(
                target, timeout=config["timeout"]
            )
        except TLSInspectionError as error:
            console.print(f"[bold red]TLS inspection failed:[/bold red] {error}")
            logger.error("TLS inspection failed: %s", error)
            return 1

        table = Table(title="TLS Certificate Inspection")
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="green")
        for field, value in tls_results.items():
            table.add_row(
                field,
                json.dumps(value, ensure_ascii=False)
                if isinstance(value, (dict, list)) else str(value),
            )
        console.print(table)

        output_path = Path(args.output) if args.output else (
            Path(config["output_dir"]) / f"{target}-tls.json"
        )
        report = {
            "tool": "ReconX",
            "module": "TLS certificate inspection",
            "target": target,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "tls": tls_results,
        }
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with output_path.open("w", encoding="utf-8") as report_file:
                json.dump(report, report_file, indent=4, ensure_ascii=False)
                report_file.write("\n")
        except OSError as error:
            console.print(
                f"[bold red]Could not save JSON report:[/bold red] {error}"
            )
            logger.error("Could not save JSON report: %s", error)
            return 1

        console.print(f"[green]JSON report saved:[/green] {output_path}")
        try:
            html_path = save_html_report(report, output_path)
        except OSError as error:
            console.print(f"[bold red]Could not save HTML report:[/bold red] {error}")
            logger.error("Could not save HTML report: %s", error)
            return 1
        console.print(f"[green]HTML report saved:[/green] {html_path}")
        logger.info("TLS inspection completed for %s", target)

    if args.http_headers:
        try:
            header_results = inspect_http_security_headers(
                target, timeout=config["timeout"]
            )
        except HTTPSecurityHeadersError as error:
            console.print(f"[bold red]HTTP header inspection failed:[/bold red] {error}")
            logger.error("HTTP header inspection failed: %s", error)
            return 1

        table = Table(title="HTTP Security Headers")
        table.add_column("Header", style="cyan")
        table.add_column("Status", style="green")
        table.add_column("Value")
        for name, details in header_results["headers"].items():
            table.add_row(
                name,
                "[green]Present[/green]" if details["present"] else "[yellow]Missing[/yellow]",
                details["value"] or "-",
            )
        console.print(table)
        console.print(
            f"HTTP status: {header_results['status_code']} | "
            f"Present: {header_results['headers_present']} | "
            f"Missing: {header_results['headers_missing']}"
        )

        output_path = Path(args.output) if args.output else (
            Path(config["output_dir"]) / f"{target}-http-headers.json"
        )
        report = {
            "tool": "ReconX",
            "module": "HTTP security header analysis",
            "target": target,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "http_security_headers": header_results,
        }
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with output_path.open("w", encoding="utf-8") as report_file:
                json.dump(report, report_file, indent=4, ensure_ascii=False)
                report_file.write("\\n")
        except OSError as error:
            console.print(f"[bold red]Could not save JSON report:[/bold red] {error}")
            logger.error("Could not save JSON report: %s", error)
            return 1

        console.print(f"[green]JSON report saved:[/green] {output_path}")
        try:
            html_path = save_html_report(report, output_path)
        except OSError as error:
            console.print(f"[bold red]Could not save HTML report:[/bold red] {error}")
            logger.error("Could not save HTML report: %s", error)
            return 1
        console.print(f"[green]HTML report saved:[/green] {html_path}")
        logger.info("HTTP security header inspection completed for %s", target)

    if args.whois:
        try:
            ipaddress.ip_address(target)
        except ValueError:
            pass
        else:
            console.print(
                "[bold red]WHOIS lookup requires a domain name, not an IP address.[/bold red]"
            )
            return 1

        try:
            whois_results = lookup_whois(target, timeout=config["timeout"])
        except WHOISLookupError as error:
            console.print(f"[bold red]WHOIS lookup failed:[/bold red] {error}")
            logger.error("WHOIS lookup failed: %s", error)
            return 1

        table = Table(title="WHOIS Information")
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="green")
        for field, value in whois_results.items():
            table.add_row(field, json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value))
        console.print(table)

        output_path = Path(args.output) if args.output else (
            Path(config["output_dir"]) / f"{target}-whois.json"
        )
        report = {
            "tool": "ReconX",
            "module": "WHOIS lookup",
            "target": target,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "whois": whois_results,
        }

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with output_path.open("w", encoding="utf-8") as report_file:
                json.dump(report, report_file, indent=4, ensure_ascii=False)
                report_file.write("\n")
        except OSError as error:
            console.print(
                f"[bold red]Could not save JSON report:[/bold red] {error}"
            )
            logger.error("Could not save JSON report: %s", error)
            return 1

        console.print(f"[green]JSON report saved:[/green] {output_path}")
        try:
            html_path = save_html_report(report, output_path)
        except OSError as error:
            console.print(f"[bold red]Could not save HTML report:[/bold red] {error}")
            logger.error("Could not save HTML report: %s", error)
            return 1
        console.print(f"[green]HTML report saved:[/green] {html_path}")
        logger.info("WHOIS lookup completed for %s", target)

    logger.info("ReconX initialized successfully")
    logger.info("Target validated: %s", target)

    console.print(
        "\n[bold green]ReconX foundation initialized successfully![/bold green]"
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
