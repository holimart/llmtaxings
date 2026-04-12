"""XML validation against XSD schemas for Czech tax forms."""

from pathlib import Path
from dataclasses import dataclass
from lxml import etree
from rich.console import Console
from rich.table import Table

console = Console()

# Schema URLs and local paths
SCHEMA_URLS = {
    "DPHDP3": "https://adisspr.mfcr.cz/adis/jepo/schema/dphdp3_epo2.xsd",
    "DPHKH1": "https://adisspr.mfcr.cz/adis/jepo/schema/dphkh1_epo2.xsd",
    "DPFDP7": "https://adisspr.mfcr.cz/adis/jepo/schema/dpfdp7_epo2.xsd",
    "DPPDP9": "https://adisspr.mfcr.cz/adis/jepo/schema/dppdp9_epo2.xsd",
}

SCHEMA_FILES = {
    "DPHDP3": "dphdp3_epo2.xsd",
    "DPHKH1": "dphkh1_epo2.xsd",
    "DPFDP7": "dpfdp7_epo2.xsd",
    "DPPDP9": "dppdp9_epo2.xsd",
}


@dataclass
class ValidationError:
    """A validation error from XSD or EPO."""

    line: int | None
    column: int | None
    message: str
    error_type: str = "XSD"  # XSD, K (critical), S (structure), N, P, I


@dataclass
class ValidationResult:
    """Result of XML validation."""

    valid: bool
    form_type: str | None
    errors: list[ValidationError]
    warnings: list[ValidationError]


class TaxValidator:
    """Validates Czech tax XML files against XSD schemas."""

    def __init__(self, schema_dir: Path | str | None = None):
        """Initialize validator with schema directory.

        Args:
            schema_dir: Directory containing XSD schemas. Defaults to ./schemas/
        """
        if schema_dir is None:
            # Try to find schemas relative to this file or in current dir
            self.schema_dir = Path(__file__).parent.parent.parent.parent / "schemas"
            if not self.schema_dir.exists():
                self.schema_dir = Path("./schemas")
        else:
            self.schema_dir = Path(schema_dir)

        self._schema_cache: dict[str, etree.XMLSchema] = {}

    def detect_form_type(self, xml_path: Path | str) -> str | None:
        """Detect the form type from an XML file.

        Looks for elements like DPHDP3, DPHKH1, DPFDP7, etc. under Pisemnost root.
        """
        try:
            tree = etree.parse(str(xml_path))
            root = tree.getroot()

            # Check if root is Pisemnost
            if root.tag == "Pisemnost":
                for child in root:
                    tag = child.tag
                    # Remove namespace if present
                    if "}" in tag:
                        tag = tag.split("}")[1]
                    if tag in SCHEMA_FILES:
                        return tag

            # Also check root element directly
            tag = root.tag
            if "}" in tag:
                tag = tag.split("}")[1]
            if tag in SCHEMA_FILES:
                return tag

            return None
        except Exception:
            return None

    def get_schema(self, form_type: str) -> etree.XMLSchema:
        """Load and cache XSD schema for a form type."""
        if form_type in self._schema_cache:
            return self._schema_cache[form_type]

        schema_file = SCHEMA_FILES.get(form_type)
        if not schema_file:
            raise ValueError(f"Unknown form type: {form_type}")

        schema_path = self.schema_dir / schema_file
        if not schema_path.exists():
            raise FileNotFoundError(
                f"Schema not found: {schema_path}\n"
                f"Run 'just fetch-schemas' to download schemas."
            )

        schema_doc = etree.parse(str(schema_path))
        schema = etree.XMLSchema(schema_doc)
        self._schema_cache[form_type] = schema
        return schema

    def validate(
        self, xml_path: Path | str, form_type: str | None = None
    ) -> ValidationResult:
        """Validate an XML file against its XSD schema.

        Args:
            xml_path: Path to the XML file
            form_type: Form type (DPHDP3, DPHKH1, etc.). Auto-detected if not provided.

        Returns:
            ValidationResult with validity status and any errors
        """
        xml_path = Path(xml_path)
        errors: list[ValidationError] = []
        warnings: list[ValidationError] = []

        # Parse XML
        try:
            doc = etree.parse(str(xml_path))
        except etree.XMLSyntaxError as e:
            return ValidationResult(
                valid=False,
                form_type=None,
                errors=[ValidationError(e.lineno, e.offset, str(e), "XML")],
                warnings=[],
            )

        # Detect form type if not provided
        if form_type is None:
            form_type = self.detect_form_type(xml_path)
            if form_type is None:
                return ValidationResult(
                    valid=False,
                    form_type=None,
                    errors=[
                        ValidationError(
                            None,
                            None,
                            "Could not detect form type. Expected Pisemnost root with "
                            "DPHDP3, DPHKH1, DPFDP7, or DPPDP9 child element.",
                            "STRUCTURE",
                        )
                    ],
                    warnings=[],
                )

        # Load schema
        try:
            schema = self.get_schema(form_type)
        except (ValueError, FileNotFoundError) as e:
            return ValidationResult(
                valid=False,
                form_type=form_type,
                errors=[ValidationError(None, None, str(e), "SCHEMA")],
                warnings=[],
            )

        # Validate
        is_valid = schema.validate(doc)

        for error in schema.error_log:
            ve = ValidationError(
                line=error.line,
                column=error.column,
                message=error.message,
                error_type="XSD",
            )
            if error.level_name == "WARNING":
                warnings.append(ve)
            else:
                errors.append(ve)

        return ValidationResult(
            valid=is_valid, form_type=form_type, errors=errors, warnings=warnings
        )

    def print_result(self, result: ValidationResult, xml_path: str | Path) -> None:
        """Print validation result in a formatted way."""
        if result.valid:
            console.print(f"[green]✓[/green] {xml_path} - Valid {result.form_type or 'XML'}")
        else:
            console.print(f"[red]✗[/red] {xml_path} - Invalid")

            if result.errors:
                table = Table(title="Validation Errors", show_header=True)
                table.add_column("Line", style="cyan", width=6)
                table.add_column("Type", style="yellow", width=8)
                table.add_column("Message", style="red")

                for err in result.errors:
                    line = str(err.line) if err.line else "-"
                    table.add_row(line, err.error_type, err.message)

                console.print(table)

        if result.warnings:
            for warn in result.warnings:
                console.print(f"[yellow]⚠[/yellow] Line {warn.line}: {warn.message}")


def validate_file(xml_path: str | Path, schema_dir: str | Path | None = None) -> bool:
    """Convenience function to validate a single file.

    Returns True if valid, False otherwise.
    """
    validator = TaxValidator(schema_dir)
    result = validator.validate(xml_path)
    validator.print_result(result, xml_path)
    return result.valid
