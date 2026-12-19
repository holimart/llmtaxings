# Czech Tax Tools - Justfile
# Run with: just <recipe>

# Default recipe - show help
default:
    @just --list

# Install dependencies using uv
install:
    uv pip install -e ".[dev]"

# Sync dependencies (faster than install for updates)
sync:
    uv sync

# Fetch all XSD schemas from tax portal
fetch-schemas:
    ./scripts/fetch_schemas.sh

# Validate a tax XML file against its schema
validate FILE:
    python -m czech_tax.cli validate "{{FILE}}"

# Validate all XML files in a directory
validate-all DIR="./data":
    find "{{DIR}}" -name "*.xml" -exec python -m czech_tax.cli validate {} \;

# Test validation against EPO API (no submission)
test-epo FILE:
    python -m czech_tax.cli test-epo "{{FILE}}"

# Get URL to open form in browser with pre-filled data
open-form FILE:
    python -m czech_tax.cli open-form "{{FILE}}"

# Fetch ČNB exchange rates for a date
exchange-rate DATE="" CURRENCY="EUR":
    python -m czech_tax.cli exchange-rate --date "{{DATE}}" --currency "{{CURRENCY}}"

# Generate empty template for a tax form
template FORM_TYPE:
    python -m czech_tax.cli template "{{FORM_TYPE}}"

# Run all tests
test:
    pytest -v

# Run tests with coverage
test-cov:
    pytest --cov=czech_tax --cov-report=term-missing

# Lint code
lint:
    ruff check src/

# Format code
fmt:
    ruff format src/

# Type check
typecheck:
    mypy src/

# Full check before commit
check: lint typecheck test

# Close a manual batch with the shared lifecycle checks.
turn-end:
    uv run langywrap turn-end .

# Clean temporary files
clean:
    rm -rf __pycache__ .pytest_cache .mypy_cache .ruff_cache
    find . -name "*.pyc" -delete
    find . -name "__pycache__" -type d -delete

# Show XML structure info for a form type
info FORM_TYPE:
    python -m czech_tax.cli info "{{FORM_TYPE}}"
