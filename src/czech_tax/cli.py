"""Command-line interface for Czech tax tools."""

from datetime import date, datetime
from pathlib import Path
import typer
from rich.console import Console
from rich.table import Table

from czech_tax.validator import TaxValidator, SCHEMA_FILES
from czech_tax.api import EpoClient
from czech_tax.cnb import CnbRates
from textify import TxtifyError, TxtifyOptions, txtify_tree

from czech_tax.generator.cli_cmd import generator_app

app = typer.Typer(help="Czech tax XML validation and tools")
app.add_typer(generator_app, name="generate")
console = Console()


@app.command("txtify")
def txtify(
    src_dir: Path = typer.Argument(..., help="Source directory to txtify"),
    dst_dir: Path = typer.Argument(..., help="Target directory (mirrors structure)"),
    overwrite: bool = typer.Option(False, "--overwrite", help="Overwrite existing outputs"),
    jobs: int = typer.Option(1, "--jobs", help="Parallel jobs for non-container files"),
    pdf_password: str = typer.Option(None, "--pdf-password", help="PDF password (if needed)"),
    ocr_lang: str = typer.Option(
        "ces+eng", "--ocr-lang", help="Tesseract languages (e.g. ces+eng)"
    ),
) -> None:
    """Mirror a directory tree, copying text files and extracting text from binaries."""
    try:
        opts = TxtifyOptions(
            overwrite=overwrite,
            jobs=max(1, jobs),
            pdf_password=pdf_password,
            ocr_lang=ocr_lang,
        )
        stats = txtify_tree(src_dir, dst_dir, opts=opts)
    except TxtifyError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)

    console.print("\n[cyan]Txtify complete[/cyan]")
    console.print(f"  Scanned:   {stats.scanned_files}")
    console.print(f"  Copied:    {stats.copied_text_files}")
    console.print(f"  Extracted (text):  {stats.extracted_text_files}")
    console.print(f"  Extracted (table): {stats.extracted_table_files}")
    console.print(f"  Failed:    {stats.failed_files}\n")


@app.command()
def validate(
    xml_file: Path = typer.Argument(..., help="Path to XML file to validate"),
    schema_dir: Path = typer.Option(
        None, "--schema-dir", "-s", help="Directory containing XSD schemas"
    ),
    form_type: str = typer.Option(
        None, "--type", "-t", help="Form type (DPHDP3, DPHKH1, DPFDP7, DPPDP9)"
    ),
) -> None:
    """Validate a tax XML file against its XSD schema."""
    if not xml_file.exists():
        console.print(f"[red]Error:[/red] File not found: {xml_file}")
        raise typer.Exit(1)

    validator = TaxValidator(schema_dir)
    result = validator.validate(xml_file, form_type)
    validator.print_result(result, xml_file)

    if not result.valid:
        raise typer.Exit(1)


@app.command("test-epo")
def test_epo(
    xml_file: Path = typer.Argument(..., help="Path to XML file to validate"),
    email: str = typer.Option(None, "--email", "-e", help="Email for notifications"),
) -> None:
    """Validate XML via EPO API in test mode (no submission)."""
    if not xml_file.exists():
        console.print(f"[red]Error:[/red] File not found: {xml_file}")
        raise typer.Exit(1)

    client = EpoClient(email)
    result = client.validate(xml_file)
    client.print_validation_result(result, xml_file)

    if not result.success:
        raise typer.Exit(1)


@app.command("open-form")
def open_form(
    xml_file: Path = typer.Argument(..., help="Path to XML file"),
) -> None:
    """Upload XML and get URL to edit in EPO web form."""
    if not xml_file.exists():
        console.print(f"[red]Error:[/red] File not found: {xml_file}")
        raise typer.Exit(1)

    client = EpoClient()
    result = client.get_form_url(xml_file)

    if result.success and result.url:
        console.print(f"\n[green]Form URL (valid ~30 minutes):[/green]")
        console.print(f"  {result.url}\n")
    else:
        console.print(f"[red]Error:[/red] Failed to get form URL")
        if result.errors:
            for err in result.errors:
                console.print(f"  - {err.message}")
        raise typer.Exit(1)


@app.command("exchange-rate")
def exchange_rate(
    currency: str = typer.Option("EUR", "--currency", "-c", help="Currency code"),
    for_date: str = typer.Option(None, "--date", "-d", help="Date (DD.MM.YYYY or YYYY-MM-DD)"),
) -> None:
    """Get ČNB exchange rate for a currency."""
    cnb = CnbRates()

    parsed_date = None
    if for_date:
        for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
            try:
                parsed_date = datetime.strptime(for_date, fmt).date()
                break
            except ValueError:
                continue

    rate = cnb.get_rate(currency.upper(), parsed_date)

    if rate:
        console.print(f"\n[cyan]ČNB Exchange Rate[/cyan]")
        console.print(f"  Currency: {rate.currency} ({rate.country})")
        console.print(f"  Date: {rate.date.strftime('%d.%m.%Y')}")
        console.print(f"  Rate: {rate.amount} {rate.currency} = {rate.rate} CZK")
        console.print(f"  Per unit: 1 {rate.currency} = {rate.rate_per_unit:.4f} CZK\n")
    else:
        console.print(f"[red]Error:[/red] Rate not found for {currency}")
        raise typer.Exit(1)


@app.command()
def template(
    form_type: str = typer.Argument(..., help="Form type (DPHDP3, DPHKH1, DPFDP7, DPPDP9)"),
    output: Path = typer.Option(None, "--output", "-o", help="Output file path"),
) -> None:
    """Generate an empty template for a tax form."""
    form_type = form_type.upper()

    if form_type not in SCHEMA_FILES:
        console.print(f"[red]Error:[/red] Unknown form type: {form_type}")
        console.print(f"Available types: {', '.join(SCHEMA_FILES.keys())}")
        raise typer.Exit(1)

    templates = {
        "DPHDP3": """<?xml version="1.0" encoding="UTF-8"?>
<Pisemnost nazevSW="czech-tax-tools" verzeSW="0.1.0">
  <DPHDP3 verzePis="03.01">
    <!-- VetaD: Declaration header -->
    <VetaD
      rok=""
      mesic=""
      dapdph_forma="B"
      typ_platce="P"
    />
    <!-- VetaP: Taxpayer identification -->
    <VetaP
      dic=""
      c_ufo=""
      typ_ds="P"
    />
    <!-- Veta1: Output tax (sales) -->
    <Veta1
      obrat23="0"
      dan23="0"
    />
    <!-- Veta4: Input tax (purchases) -->
    <Veta4
      odp_tuz23_pln="0"
    />
    <!-- Veta6: Summary -->
    <Veta6
      dan_zocelk=""
    />
  </DPHDP3>
</Pisemnost>
""",
        "DPFDP7": """<?xml version="1.0" encoding="UTF-8"?>
<Pisemnost nazevSW="czech-tax-tools" verzeSW="0.1.0">
  <DPFDP7 verzePis="01.01">
    <!-- VetaD: Declaration header -->
    <VetaD
      rok=""
      typ_dapdpf="B"
    />
    <!-- VetaP: Taxpayer identification -->
    <VetaP
      dic=""
      c_ufo=""
      c_pracufo=""
      prijmeni=""
      jmeno=""
      dat_nar=""
      obc=""
    />
    <!-- Income from employment (Section 6) -->
    <VetaB p_pr6=""  pr6_dan="" />
    <!-- Income from self-employment (Section 7 - OSVČ) -->
    <VetaC p_pr7="" pr7_dan="" />
    <!-- Capital income (Section 8 - investments) -->
    <VetaD2 pr8="" />
    <!-- Rental income (Section 9) -->
    <VetaE pr9="" />
    <!-- Other income (Section 10) -->
    <VetaF pr10="" />
    <!-- Tax calculation -->
    <VetaZd zd="" dan="" sleva="" dan_po_sleve="" />
  </DPFDP7>
</Pisemnost>
""",
        "DPHKH1": """<?xml version="1.0" encoding="UTF-8"?>
<Pisemnost nazevSW="czech-tax-tools" verzeSW="0.1.0">
  <DPHKH1 verzePis="04.01">
    <!-- VetaD: Declaration header -->
    <VetaD
      rok=""
      mesic=""
      khdph_forma="B"
    />
    <!-- VetaP: Taxpayer identification -->
    <VetaP
      dic=""
      c_ufo=""
      typ_ds="P"
    />
    <!-- Section A: Completed transactions (sales) -->
    <!-- VetaA1: Standard rate sales over 10,000 CZK -->
    <!-- VetaA2: Sales with reverse charge -->

    <!-- Section B: Received transactions (purchases) -->
    <!-- VetaB1: Purchases over 10,000 CZK -->
    <!-- VetaB2: Received with reverse charge -->
  </DPHKH1>
</Pisemnost>
""",
        "DPPDP9": """<?xml version="1.0" encoding="UTF-8"?>
<Pisemnost nazevSW="czech-tax-tools" verzeSW="0.1.0">
  <DPPDP9 verzePis="01.01">
    <!-- VetaD: Declaration header -->
    <VetaD
      rok=""
      typ_dapdpp="B"
    />
    <!-- VetaP: Company identification -->
    <VetaP
      dic=""
      c_ufo=""
      nazev=""
      typ_ds="P"
    />
    <!-- Financial results -->
    <Veta1 vysledek="" />
    <!-- Tax calculation -->
    <VetaZd zd="" dan="" />
  </DPPDP9>
</Pisemnost>
""",
    }

    template_content = templates.get(form_type, "")

    if output:
        output.write_text(template_content, encoding="utf-8")
        console.print(f"[green]✓[/green] Template written to {output}")
    else:
        console.print(template_content)


@app.command()
def info(
    form_type: str = typer.Argument(..., help="Form type to get info about"),
) -> None:
    """Show information about a tax form type."""
    form_type = form_type.upper()

    info_data = {
        "DPHDP3": {
            "name": "VAT Return (Přiznání k DPH)",
            "frequency": "Monthly or Quarterly",
            "deadline": "25th of following month",
            "schema": "dphdp3_epo2.xsd",
            "sections": [
                ("VetaD", "Declaration header (period, type)"),
                ("VetaP", "Taxpayer identification"),
                ("Veta1", "Output tax - domestic sales"),
                ("Veta2", "Supplies outside Czech Republic"),
                ("Veta3", "Additional supplies"),
                ("Veta4", "Input tax - purchases"),
                ("Veta5", "Special regimes"),
                ("Veta6", "Summary and tax payable"),
            ],
        },
        "DPHKH1": {
            "name": "VAT Control Statement (Kontrolní hlášení)",
            "frequency": "Monthly (legal entities) or Quarterly (individuals)",
            "deadline": "25th of following month",
            "schema": "dphkh1_epo2.xsd",
            "sections": [
                ("VetaD", "Declaration header"),
                ("VetaP", "Taxpayer identification"),
                ("VetaA1-A5", "Completed transactions (sales)"),
                ("VetaB1-B3", "Received transactions (purchases)"),
            ],
        },
        "DPFDP7": {
            "name": "Personal Income Tax Return (Daň z příjmů FO)",
            "frequency": "Annual",
            "deadline": "April 1 (paper), May 1 (electronic), July 1 (with tax advisor)",
            "schema": "dpfdp7_epo2.xsd",
            "sections": [
                ("VetaD", "Declaration header"),
                ("VetaP", "Personal identification"),
                ("VetaB / Section 6", "Employment income"),
                ("VetaC / Section 7", "Self-employment income (OSVČ)"),
                ("VetaD2 / Section 8", "Capital income (investments, dividends)"),
                ("VetaE / Section 9", "Rental income"),
                ("VetaF / Section 10", "Other income"),
                ("VetaZd", "Tax calculation and credits"),
            ],
        },
        "DPPDP9": {
            "name": "Corporate Income Tax Return (Daň z příjmů PO)",
            "frequency": "Annual",
            "deadline": "3 months after fiscal year end (6 months with advisor)",
            "schema": "dppdp9_epo2.xsd",
            "sections": [
                ("VetaD", "Declaration header"),
                ("VetaP", "Company identification"),
                ("Veta1-", "Financial results and adjustments"),
                ("VetaZd", "Tax base and calculation"),
            ],
        },
    }

    if form_type not in info_data:
        console.print(f"[red]Error:[/red] Unknown form type: {form_type}")
        console.print(f"Available types: {', '.join(info_data.keys())}")
        raise typer.Exit(1)

    data = info_data[form_type]

    console.print(f"\n[bold cyan]{form_type}[/bold cyan]: {data['name']}")
    console.print(f"Frequency: {data['frequency']}")
    console.print(f"Deadline: {data['deadline']}")
    console.print(f"Schema: {data['schema']}")
    console.print()

    table = Table(title="XML Sections", show_header=True)
    table.add_column("Element", style="cyan")
    table.add_column("Description")

    for section, desc in data["sections"]:
        table.add_row(section, desc)

    console.print(table)
    console.print()


if __name__ == "__main__":
    app()
