"""Typer sub-app for the DPFDP7 XML generator.

Wired into the main CLI with::

    from czech_tax.generator.cli_cmd import generator_app
    app.add_typer(generator_app, name="generate")

Commands
--------
    cztax generate dpfdp7 INPUT_FILE [--output] [--audit] [--explain] [--explain-field]
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from czech_tax.generator.engine import GeneratorEngine
from czech_tax.generator.explainer import print_all_fields, print_field

console = Console()

generator_app = typer.Typer(
    name="generate",
    help="Generate Czech tax XML from YAML input.",
    no_args_is_help=True,
)


@generator_app.command("dpfdp7")
def generate_dpfdp7(
    input_file: Optional[Path] = typer.Argument(
        None,
        help="Path to YAML input file (omit when using --explain / --explain-field).",
        exists=False,
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output XML file path (default: input_file with .xml suffix).",
    ),
    audit: bool = typer.Option(
        False,
        "--audit",
        help="Write a Markdown audit report alongside the XML.",
    ),
    audit_output: Optional[Path] = typer.Option(
        None,
        "--audit-output",
        help="Path for the audit report (default: input.audit.md).",
    ),
    explain: bool = typer.Option(
        False,
        "--explain",
        help="Print documentation for all YAML fields and exit.",
    ),
    explain_field: Optional[str] = typer.Option(
        None,
        "--explain-field",
        help="Print documentation for a single YAML field path and exit.",
    ),
    amendment: Optional[Path] = typer.Option(
        None,
        "--amendment",
        help="Path to original XML for a supplementary (dodatečné) return.",
    ),
    no_validate: bool = typer.Option(
        False,
        "--no-validate",
        help="Skip XSD validation after generation.",
    ),
) -> None:
    """Generate a DPFDP7 personal income tax return XML from a YAML input file.

    Examples
    --------
        cztax generate dpfdp7 data/test_2024.yaml
        cztax generate dpfdp7 data/test_2024.yaml --output /tmp/out.xml --audit
        cztax generate dpfdp7 --explain
        cztax generate dpfdp7 --explain-field deductions.pension.total_contributions
    """
    # --explain-field: show one field and exit
    if explain_field:
        print_field(explain_field)
        raise typer.Exit(0)

    # --explain: show all fields and exit
    if explain:
        print_all_fields()
        raise typer.Exit(0)

    # Require input_file for actual generation
    if input_file is None:
        console.print(
            "[red]Error:[/red] INPUT_FILE is required unless --explain or --explain-field is used."
        )
        raise typer.Exit(1)

    if not input_file.exists():
        console.print(f"[red]Error:[/red] File not found: {input_file}")
        raise typer.Exit(1)

    # Determine output path
    effective_output = output or input_file.with_suffix(".xml")

    engine = GeneratorEngine()
    exit_code = engine.run(
        yaml_path=input_file,
        output_path=effective_output,
        audit=audit,
        audit_output=audit_output,
        amendment_xml=amendment,
        skip_xsd=no_validate,
    )

    raise typer.Exit(exit_code)
