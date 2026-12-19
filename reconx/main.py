import argparse
import ipaddress
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from rich.console import Console
from rich.theme import Theme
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
from reconx.tech_fingerprint import TechnologyFingerprintError, fingerprint_web_technologies


CLI_THEME = Theme({
    "info": "cyan",
    "success": "bold green",
    "warning": "bold yellow",
    "error": "bold red",
    "muted": "dim",
})
console = Console(theme=CLI_THEME, highlight=False)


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
        Panel.fit(
            f"[bold cyan]{banner}[/bold cyan]",
            title="[bold white]ReconX[/bold white]",
            subtitle="[success]Modular Reconnaissance Toolkit[/success]",
            border_style="bright_cyan",
            padding=(0, 3),
        )
    )


def display_status(target, config):
    table = Table(
        title="[bold]Run Configuration[/bold]",
        box=None,
        show_header=False,
        padding=(0, 2),
    )

    table.add_column("Setting", style="info")
    table.add_column("Value", style="white")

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
        description="A modular reconnaissance toolkit for authorized security assessments.",
        epilog=(
            "Examples:\n"
            "  reconx --target example.com --dns\n"
            "  reconx --target example.com --subdomains\n"
            "  reconx --target example.com --tls\n"
            "  reconx --target example.com --http-headers\n"
            "  reconx --target example.com --tech\n"
            "  reconx --target example.com --whois\n\n"
            "Only assess systems you own or have explicit permission to test."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.0",
        help="Show the installed ReconX version and exit.",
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
        "--tech",
        action="store_true",
        help="Identify publicly exposed web technologies from HTTPS response clues.",
    )
    lookup_group.add_argument(
        "--whois",
        action="store_true",
        help="Retrieve WHOIS registration information for the target domain.",
    )

    parser._positionals.title = "Required arguments"
    parser._optionals.title = "Options"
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

    selected_module = next(
        (
            label for enabled, label in (
                (args.dns, "DNS lookup"),
                (args.subdomains, "Passive subdomain discovery"),
                (args.tls, "TLS certificate inspection"),
                (args.http_headers, "HTTP security headers"),
                (args.tech, "Web technology fingerprinting"),
                (args.whois, "WHOIS lookup"),
            )
            if enabled
        ),
        "Validation only",
    )
    console.print(
        Panel(
            f"[bold white]{selected_module}[/bold white]",
            title="[info]Selected operation[/info]",
            border_style="cyan",
            padding=(0, 2),
        )
    )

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

        subdomain_warning = None
        try:
            subdomains = discover_subdomains(target, timeout=config["timeout"])
        except SubdomainDiscoveryError as error:
            # CT providers are optional; if all are unavailable, report the provider failure.
            subdomains = []
            subdomain_warning = str(error)
            console.print(
                f"[bold yellow]Warning: all Certificate Transparency providers unavailable after retries; "
                f"continuing without CT results:[/bold yellow] {error}"
            )
            logger.warning("Certificate Transparency discovery unavailable: %s", error)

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
            "source": "crt.sh and SSLMate Cert Spotter (Certificate Transparency)",
            "target": target,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "subdomains": subdomains,
        }
        if subdomain_warning:
            report["warning"] = subdomain_warning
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
                report_file.write("\n")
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

    if args.tech:
        try:
            tech_results = fingerprint_web_technologies(
                target, timeout=config["timeout"]
            )
        except TechnologyFingerprintError as error:
            console.print(f"[bold red]Technology fingerprinting failed:[/bold red] {error}")
            logger.error("Technology fingerprinting failed: %s", error)
            return 1

        table = Table(title="Web Technology Fingerprinting")
        table.add_column("Technology", style="cyan")
        table.add_column("Category", style="green")
        table.add_column("Confidence")
        table.add_column("Evidence")
        if tech_results["technologies"]:
            for item in tech_results["technologies"]:
                table.add_row(item["name"], item["category"], item["confidence"], "; ".join(item["evidence"]))
        else:
            table.add_row("No technologies identified", "-", "-", "-")
        console.print(table)
        console.print(f"HTTP status: {tech_results['status_code']} | Final URL: {tech_results['final_url']}")

        output_path = Path(args.output) if args.output else (
            Path(config["output_dir"]) / f"{target}-tech.json"
        )
        report = {
            "tool": "ReconX",
            "module": "Web technology fingerprinting",
            "target": target,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "technology_fingerprint": tech_results,
        }
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with output_path.open("w", encoding="utf-8") as report_file:
                json.dump(report, report_file, indent=4, ensure_ascii=False)
                report_file.write("\n")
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
        logger.info("Web technology fingerprinting completed for %s", target)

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
        "\n[success]ReconX completed successfully.[/success]"
    )

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]ReconX interrupted by user.[/yellow]")
        sys.exit(130)
    except Exception:
        logger = setup_logger()
        logger.exception("Unexpected application error")
        console.print("[bold red]Unexpected error. Check reports/reconx.log[/bold red]")
        sys.exit(1)
