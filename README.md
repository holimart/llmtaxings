# czech-tax-tools

Czech tax XML generation and validation. Targets DPFDP7 (personal income tax), DPHDP3 (VAT), DPHKH1 (VAT control statement), DPPDP9 (road tax).

## Install

```bash
uv sync
```

`textify` (PDF/Word → text) is pulled from git — see `tool.uv.sources` in `pyproject.toml`.

## Generate a tax return

```bash
# Generate DPFDP7 XML from YAML input
cztax generate dpfdp7 input.yaml --output return.xml

# With full audit trail
cztax generate dpfdp7 input.yaml --output return.xml --audit

# Amendment (diff against prior year)
cztax generate dpfdp7 input.yaml --output amended.xml --amendment original.xml

# Field documentation
cztax generate dpfdp7 --explain
cztax generate dpfdp7 --explain-field deductions.penzijni
```

YAML schema: `meta`, `taxpayer`, `employment`, `self_employment`, `capital_income`, `other_income`, `loss_carryover`, `deductions`, `children`, `bank_account`, `attachments`. See `data/test_2024.yaml` for a full example.

## Validate

```bash
just validate FILE          # Local XSD validation
just validate-all DIR       # All XMLs in directory
just test-epo FILE          # EPO API test-mode (no submission)
just open-form FILE         # Upload and open in EPO web editor
```

## Utilities

```bash
just exchange-rate CURRENCY="EUR" DATE="01.01.2025"   # ČNB rate
just template FORM_TYPE     # Empty XML template
just info FORM_TYPE         # Form metadata
cztax txtify SRC DST        # Extract text from PDFs/Word docs
```

## Development

```bash
just test        # pytest
just test-cov    # pytest + coverage
just check       # lint + typecheck + test
just lint        # ruff check
just fmt         # ruff format
just typecheck   # mypy strict
```

## Knowledge base

| Topic | File |
|-------|------|
| General rules, deadlines, form selection | `rules/CLAUDE_TAX_RULES.md` |
| DPFDP7 field-by-field guide | `rules/DPFDP7_PERSONAL_TAX.md` |
| VAT return | `rules/DPHDP3_VAT_RETURN.md` |
| OSVČ / self-employment | `rules/OSVC_SELF_EMPLOYMENT.md` |
| Securities, dividends, crypto | `rules/INVESTMENT_TAXATION.md` |
| Mortgage, pension, DIP deductions | `rules/MORTGAGE_PENSION_DEDUCTIONS.md` |
| EPO API, XSD URLs, data mailbox | `CZECH_TAX_RESEARCH.md` |
| Generator internals, bugs fixed | `docs/generator_build_notes.md` |

## Data

Personal tax data goes in `data/` (gitignored). Real filed returns and source documents are under `examples-cases-data/` (also gitignored).
