# Claude Tax Assistant Rules

When helping with Czech tax filings in this project:

## Knowledge Sources

1. **Primary reference**: Read `rules/CLAUDE_TAX_RULES.md` for general rules
2. **Form-specific guides**:
   - `rules/DPFDP7_PERSONAL_TAX.md` - Personal income tax
   - `rules/DPHDP3_VAT_RETURN.md` - VAT returns
   - `rules/OSVC_SELF_EMPLOYMENT.md` - Self-employment
   - `rules/INVESTMENT_TAXATION.md` - Investment income
   - `rules/MORTGAGE_PENSION_DEDUCTIONS.md` - Deductions

3. **Technical reference**: `CZECH_TAX_RESEARCH.md` for API details

## Workflow

### When user provides tax data:

1. **Identify income types** (employment, OSVČ, investments, rental, other)
2. **Gather required information** for each type
3. **Calculate** according to rules in guides
4. **Generate XML** following templates in `templates/`
5. **Validate** using `just validate` and `just test-epo`

### Currency conversion:

- Use `just exchange-rate --currency EUR --date "DD.MM.YYYY"`
- Or programmatically via `czech_tax.cnb` module
- Always document the rate used

### XML generation:

- Follow structure in templates
- All amounts as integers (CZK)
- DIČ without "CZ" prefix
- Dates as DD.MM.YYYY

## Important Reminders

- Czech tax year = calendar year
- Personal tax deadline: April 1 / May 1 (electronic) / July 1 (with advisor)
- VAT deadline: 25th of following month
- Investment exemption: Securities held > 3 years (pre-2025 rules)
- Always validate before suggesting submission
- User's sensitive data goes in `data/` (gitignored)

## Tools Available

```bash
just validate FILE         # Local XSD validation
just test-epo FILE        # EPO API test validation
just open-form FILE       # Get URL for browser editing
just exchange-rate        # Fetch ČNB rates
just template FORM_TYPE   # Generate empty template
just info FORM_TYPE       # Show form information
```
