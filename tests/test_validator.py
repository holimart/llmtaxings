"""Tests for XML validator."""

import pytest
from pathlib import Path
from czech_tax.validator import TaxValidator, ValidationResult


@pytest.fixture
def validator():
    """Create validator with project schemas directory."""
    schema_dir = Path(__file__).parent.parent / "schemas"
    return TaxValidator(schema_dir)


@pytest.fixture
def templates_dir():
    """Get templates directory."""
    return Path(__file__).parent.parent / "templates"


class TestTaxValidator:
    """Test cases for TaxValidator."""

    def test_detect_form_type_dpfdp7(self, validator, templates_dir):
        """Test form type detection for personal tax."""
        xml_path = templates_dir / "dpfdp7_example.xml"
        if xml_path.exists():
            form_type = validator.detect_form_type(xml_path)
            assert form_type == "DPFDP7"

    def test_detect_form_type_dphdp3(self, validator, templates_dir):
        """Test form type detection for VAT return."""
        xml_path = templates_dir / "dphdp3_example.xml"
        if xml_path.exists():
            form_type = validator.detect_form_type(xml_path)
            assert form_type == "DPHDP3"

    def test_validate_invalid_xml(self, validator, tmp_path):
        """Test validation of malformed XML."""
        invalid_xml = tmp_path / "invalid.xml"
        invalid_xml.write_text("<invalid>not closed")

        result = validator.validate(invalid_xml)

        assert not result.valid
        assert len(result.errors) > 0

    def test_validate_missing_form_type(self, validator, tmp_path):
        """Test validation when form type cannot be detected."""
        unknown_xml = tmp_path / "unknown.xml"
        unknown_xml.write_text('<?xml version="1.0"?><Root><Unknown/></Root>')

        result = validator.validate(unknown_xml)

        assert not result.valid
        assert result.form_type is None

    def test_validation_result_dataclass(self):
        """Test ValidationResult structure."""
        result = ValidationResult(
            valid=True,
            form_type="DPFDP7",
            errors=[],
            warnings=[],
        )

        assert result.valid
        assert result.form_type == "DPFDP7"
        assert len(result.errors) == 0
