"""EPO API client for Czech tax portal."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import requests
from lxml import etree
from rich.console import Console

console = Console()

# EPO API endpoints
EPO_BASE = "https://adisspr.mfcr.cz/dpr"
EPO_SUBMIT = f"{EPO_BASE}/epo_podani"
EPO_STATUS = f"{EPO_BASE}/epo_stav"
EPO_RECEIPT = f"{EPO_BASE}/epo_prijeti"

# Error type descriptions
ERROR_TYPES = {
    "I": ("Informational", "Info only"),
    "S": ("Structure", "Blocks submission"),
    "K": ("Critical", "Blocks submission"),
    "N": ("Severe passable", "Triggers review"),
    "P": ("Passable", "Minor issue"),
    "E": ("Exception", "System error"),
}


@dataclass
class EpoError:
    """Error from EPO API response."""

    error_type: str  # I, S, K, N, P, E
    code: str
    message: str
    line: int | None = None
    field: str | None = None
    section: str | None = None

    @property
    def type_description(self) -> str:
        return ERROR_TYPES.get(self.error_type, ("Unknown", ""))[0]

    @property
    def blocks_submission(self) -> bool:
        return self.error_type in ("S", "K", "E")


@dataclass
class EpoResponse:
    """Response from EPO API."""

    success: bool
    submission_number: str | None = None
    password: str | None = None
    url: str | None = None  # For otevriFormular response
    errors: list[EpoError] | None = None
    raw_response: str | None = None


class EpoClient:
    """Client for the Czech EPO (Electronic Tax Filing) API."""

    def __init__(self, email: str | None = None):
        """Initialize EPO client.

        Args:
            email: Optional email for submission notifications
        """
        self.email = email
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "czech-tax-tools/0.1.0",
        })

    def _parse_errors(self, xml_content: bytes) -> list[EpoError]:
        """Parse error response from EPO."""
        errors = []
        try:
            root = etree.fromstring(xml_content)

            # Find all Chyba elements
            for chyba in root.iter("Chyba"):
                error = EpoError(
                    error_type=chyba.get("Typ", ""),
                    code=chyba.get("Zkr", ""),
                    message="",
                    line=int(chyba.get("Radek")) if chyba.get("Radek") else None,
                    field=chyba.get("Polozka"),
                    section=chyba.get("Oddil"),
                )
                # Get message text
                text_elem = chyba.find("Text")
                if text_elem is not None and text_elem.text:
                    error.message = text_elem.text
                errors.append(error)
        except etree.XMLSyntaxError:
            pass
        return errors

    def _parse_form_url(self, xml_content: bytes) -> str | None:
        """Parse URL from otevriFormular response."""
        try:
            root = etree.fromstring(xml_content)
            url_elem = root.find(".//Url")
            if url_elem is not None and url_elem.text:
                return url_elem.text
        except etree.XMLSyntaxError:
            pass
        return None

    def validate(self, xml_path: Path | str) -> EpoResponse:
        """Validate an XML file via EPO API without submitting.

        This uses test mode (test=1) to validate the XML structure
        and content without actually filing the tax return.

        Args:
            xml_path: Path to the XML file to validate

        Returns:
            EpoResponse with validation results
        """
        xml_path = Path(xml_path)
        if not xml_path.exists():
            raise FileNotFoundError(f"XML file not found: {xml_path}")

        with open(xml_path, "rb") as f:
            xml_content = f.read()

        params: dict[str, Any] = {"test": "1"}
        if self.email:
            params["email"] = self.email

        response = self.session.post(
            EPO_SUBMIT,
            params=params,
            data=xml_content,
            headers={"Content-Type": "application/octet-stream"},
        )

        errors = self._parse_errors(response.content)

        # In test mode, if we get TEST_REZIM info message, it's valid
        is_valid = any(
            e.code == "TEST_REZIM" and e.error_type == "I" for e in errors
        )
        # Or if there are no blocking errors
        if not is_valid:
            blocking = [e for e in errors if e.blocks_submission]
            is_valid = len(blocking) == 0 and len(errors) == 0

        return EpoResponse(
            success=is_valid,
            errors=errors,
            raw_response=response.text,
        )

    def get_form_url(self, xml_path: Path | str) -> EpoResponse:
        """Upload XML and get a URL to edit in EPO web form.

        The returned URL is valid for ~30 minutes and opens the
        EPO form with your data pre-loaded for editing.

        Args:
            xml_path: Path to the XML file

        Returns:
            EpoResponse with URL to open in browser
        """
        xml_path = Path(xml_path)
        if not xml_path.exists():
            raise FileNotFoundError(f"XML file not found: {xml_path}")

        with open(xml_path, "rb") as f:
            xml_content = f.read()

        params = {"otevriFormular": "1"}

        response = self.session.post(
            EPO_SUBMIT,
            params=params,
            data=xml_content,
            headers={"Content-Type": "application/octet-stream"},
        )

        url = self._parse_form_url(response.content)
        errors = self._parse_errors(response.content) if not url else None

        return EpoResponse(
            success=url is not None,
            url=url,
            errors=errors,
            raw_response=response.text,
        )

    def check_status(self, submission_number: str, password: str) -> EpoResponse:
        """Check the status of a submission.

        Args:
            submission_number: The submission number (Číslo podání)
            password: The password returned when submitting

        Returns:
            EpoResponse with status information
        """
        response = self.session.post(
            EPO_STATUS,
            data={"C": submission_number, "H": password},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

        return EpoResponse(
            success=response.status_code == 200,
            submission_number=submission_number,
            raw_response=response.text,
        )

    def print_validation_result(self, result: EpoResponse, xml_path: str | Path) -> None:
        """Print validation result in a formatted way."""
        from rich.table import Table

        if result.success:
            console.print(
                f"[green]✓[/green] {xml_path} - EPO validation passed (test mode)"
            )
        else:
            console.print(f"[red]✗[/red] {xml_path} - EPO validation failed")

        if result.errors:
            table = Table(title="EPO Validation Errors", show_header=True)
            table.add_column("Type", style="yellow", width=12)
            table.add_column("Code", style="cyan", width=15)
            table.add_column("Line", width=6)
            table.add_column("Message", style="red")

            for err in result.errors:
                line = str(err.line) if err.line else "-"
                type_style = "green" if err.error_type == "I" else "red"
                table.add_row(
                    f"[{type_style}]{err.type_description}[/{type_style}]",
                    err.code,
                    line,
                    err.message,
                )

            console.print(table)


def validate_via_epo(xml_path: str | Path, email: str | None = None) -> bool:
    """Convenience function to validate a file via EPO API.

    Returns True if valid, False otherwise.
    """
    client = EpoClient(email)
    result = client.validate(xml_path)
    client.print_validation_result(result, xml_path)
    return result.success
