# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

`czech-tax-tools` generates and validates Czech tax XML filings. Primary focus: DPFDP7 personal income tax. Secondary: DPHDP3 VAT returns, DPHKH1 VAT control statements.

## Commands

```bash
# Setup
uv sync                              # Install dependencies

# Validate
just validate FILE                   # XSD validation
just validate-all DIR                # Validate all XMLs in dir (default: ./data)
just test-epo FILE                   # EPO API test-mode (no submission)
just open-form FILE                  # Upload and get EPO web URL

# Generate
cztax generate dpfdp7 input.yaml --output return.xml
cztax generate dpfdp7 input.yaml --output return.xml --audit
cztax generate dpfdp7 input.yaml --output amended.xml --amendment original.xml
cztax generate dpfdp7 --explain                    # All field docs
cztax generate dpfdp7 --explain-field meta.rok     # Single field deep-dive

# Lookup
just exchange-rate CURRENCY="EUR" DATE="01.01.2025"
just template FORM_TYPE              # Empty XML template (DPFDP7, DPHDP3, DPHKH1, DPPDP9)
just info FORM_TYPE                  # Form metadata

# Dev
just test                            # pytest
just test-cov                        # pytest with coverage
just lint                            # ruff check
just fmt                             # ruff format
just typecheck                       # mypy strict
just check                           # lint + typecheck + test
```

After a manual batch, run `just turn-end` and fix any required failures before closing work.

## Architecture

```
src/czech_tax/
├── cli.py            # Typer app: validate, test-epo, open-form, exchange-rate, template, info, txtify
├── validator.py      # TaxValidator — XSD validation, SCHEMA_FILES dict
├── api.py            # EpoClient — POST to adisspr.mfcr.cz (test + form URL)
├── cnb.py            # CnbRates — ČNB XML API for exchange rates
└── generator/
    ├── schema.py     # Pydantic v2 input models (YAML → Python)
    ├── calculator.py # Tax arithmetic (decimal.Decimal only — no floats)
    ├── warnings.py   # 30 structured warnings W-601…W-4002 (ERROR/WARNING/INFO)
    ├── explainer.py  # FIELD_DOCS registry, 25 YAML paths with § citations
    ├── xml_builder.py# lxml assembly of all Veta* elements (order-sensitive for EPO)
    ├── engine.py     # Orchestrator: YAML → Pydantic → warnings → calc → XML → XSD check
    └── cli_cmd.py    # Typer sub-app mounted as `cztax generate`
```

### Generator Pipeline

1. YAML parsed by `schema.py` Pydantic models
2. `warnings.py` runs 30 checks (caps, thresholds, classifications)
3. `calculator.py` computes all sections using `decimal.Decimal`:
   - §6 employment ZD, §7 self-employment (flat-rate or actual), §8 capital, §10 other
   - §34 loss carryover offset
   - §15 deductions: mortgage, pension, life insurance, charity, DIP
   - §35 credits: basic taxpayer (30,840), spouse, children, disability
   - 15%/23% bracket split (threshold: 1,582,812 for 2024; 1,676,052 for 2025)
   - §38f foreign tax credit ceiling
4. `xml_builder.py` assembles Veta* elements (attributes-only, no child text)
5. `engine.py` runs post-generation XSD self-check

### YAML Input Schema (top-level keys)

```yaml
meta:           # rok (tax year), typ_danoveho_priznani
taxpayer:       # dic, jmeno, adresa, ...
employment:     # list of employers (§6)
self_employment:# OSVČ (§7), with pausal_vydaje or skutecne_vydaje
capital_income: # §8 — dividends, interest
other_income:   # §10 — securities, crypto, rental; per-row (no cross-type netting)
loss_carryover: # §34 carry-forward from prior years
deductions:     # §15 — hypoteka, penzijni, zivotni_pojisteni, dary, dip
children:       # per-child credits
bank_account:   # refund routing
attachments:    # list of files to embed (base64)
```

### Critical Calculation Rules

- All rounding: `ROUND_FLOOR` via `decimal.Decimal.to_integral_value`
- `§10` losses: floor each row at 0; no cross-type netting allowed
- Pension deduction: only contributions > 1,000 CZK/month count; cap 24,000 CZK (2024), 48,000 CZK (2025)
- Mortgage interest cap: 300,000 CZK for loans pre-2021; 150,000 CZK for 2021+
- Known deviation: §38f foreign credit ceiling ~22 CZK vs STORMWARE (documented in `docs/generator_build_notes.md`)

### XML Conventions

- All amounts as integers (CZK, no decimals)
- DIČ without "CZ" prefix
- Dates as DD.MM.YYYY
- Attributes-only elements (EPO rejects child text)
- Veta* element order is EPO-required

## Knowledge References

| Topic | File |
|-------|------|
| General tax rules, deadlines, form selection | `rules/CLAUDE_TAX_RULES.md` |
| DPFDP7 section-by-section field guide | `rules/DPFDP7_PERSONAL_TAX.md` |
| VAT return structure | `rules/DPHDP3_VAT_RETURN.md` |
| OSVČ flat-rate, insurance obligations | `rules/OSVC_SELF_EMPLOYMENT.md` |
| Securities, dividends, crypto, forex | `rules/INVESTMENT_TAXATION.md` |
| Mortgage, pension, life insurance, DIP | `rules/MORTGAGE_PENSION_DEDUCTIONS.md` |
| EPO API, XSD URLs, data mailbox specs | `CZECH_TAX_RESEARCH.md` |
| Generator bugs fixed, accuracy vs real return | `docs/generator_build_notes.md` |

## Sensitive Data

`data/` is gitignored — all personal tax data lives there. Example YAML: `data/test_2024.yaml`.

Real filed XMLs and source documents are under `examples-cases-data/` (also gitignored).

## Skills (`.claude/skills/`)

Three multi-step workflow skills:
- **map-tax-docs** — classify a directory of textified documents into tax categories, write `source-map.md`
- **build-dpfdp7** — full pipeline from `source-map.md` → resolve open issues → YAML → XML → validate
- **validate-tax-return** — XSD + EPO test-mode validation of all XMLs in `vysledek/`

## Dependency Note

`textify` is a local/git dependency (PDF/Word → text extraction). Source: `https://github.com/holimart/textify`. If offline, `just sync` may fail — use `uv pip install -e ".[dev]"` with a cached version.

<!-- langywrap:doc-rules begin (seeded by langywrap scripts/seed_doc_rules.py) -->
## Documentation rules (operator, 2026-12-06)

These two hold together.

1. **Say how to get a fact, not the fact.** Counts, versions, pins, paths, statuses and "what
   runs now" go stale. Write the command, query, file and field, or generated block that yields
   the value. When you find stale documentation, repair it in this manner: replace the stale
   fact with the way to obtain it (a value kept for the reader carries the date it was read); do
   not only overwrite it with today's value.
2. **Next to code, write only what the code cannot tell you.** Docstrings, comments and READMEs
   beside source state what is unknowable from the source file: why it is this way, what was
   tried and failed, the incident or measurement behind a rule or constant, the invariant other
   files rely on, what must change together. Do not restate what the file already says.
<!-- langywrap:doc-rules end -->

<!-- langywrap-docs-vs-code:begin 2026-11-16 -->
**Docs versus code.** When a repository's documentation and its existing code disagree, follow the conventions used in the existing code, and in your final reply point out each inconsistency you found between the documentation and the code.
<!-- langywrap-docs-vs-code:end -->

<!-- operator-words-masterplan:v1 (seeded from langywrap; same text in every registered project) -->
## The operator's words and the masterplan (operator, 2026-12-08)

Operator, 2026-12-08: "keepig what i say is a claude.md and golde idea addition too, make claude.md always know a
masterplan and always add what I say to it in a meaningfull way".

1. **This file always knows the masterplan.** Find it: `git ls-files | grep -i masterplan`. If that prints nothing,
   the first goal the operator states creates `docs/MASTERPLAN.md`. If it prints several, a line under this list
   names which plan governs what. Work that no masterplan goal covers is named as such before it starts.
2. **What the operator types is kept in the same turn.** A goal, correction, definition or standing rule he types
   goes into the masterplan before the turn ends: his words quoted and dated, placed in the section they change, the
   text they replace marked as replaced. A dated log line alone does not count; the plan must read differently
   afterwards. Words relayed by another agent are marked as relayed, and are not his until he types them.
3. **Reread, do not recall.** The masterplan is opened from disk at session start, at every tick or cycle, and
   first thing after a context summary. Where a summary and the file disagree, the file wins. An ask he had to
   repeat is a finding: write which ask and why it did not hold.
4. **Each goal names its finish and its stop** (hub recommendation, 2026-12-08, not an operator word): what counts
   as done, as a statement or result someone else can check, and the date or condition at which the line is
   dropped. Reports are not a finish.

Why: a context summary keeps what can be reread from disk and drops what was only typed. In one twelve-week steward
session his corrections were absent from the summaries that followed them and he repeated the same asks up to
sixteen times (hub investigation of 2026-12-08; pattern and antidote in langywrap `docs/GOLD-IDEAS.md`, "The
operator's words are state").
