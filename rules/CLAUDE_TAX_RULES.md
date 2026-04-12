# Claude Czech Tax Filing Rules

This document provides rules and guidelines for Claude to assist with Czech tax filings. Use this as a reference when helping fill tax XML forms.

## General Principles

### Tax Year and Deadlines
- Czech tax year = calendar year (January 1 - December 31)
- Personal income tax deadline: April 1 (paper), May 1 (electronic), July 1 (with tax advisor)
- VAT: 25th day of month following the period
- All amounts in XML are in CZK (Czech Koruna)
- Amounts are integers (no decimal places) unless specified otherwise

### Currency Conversion Rules
For foreign income/transactions:
1. Use ČNB (Czech National Bank) exchange rate
2. For single transactions: rate on the date of transaction
3. For annual reporting: can use annual average rate
4. Document the rate used and source

### DIČ (Tax ID) Format
- Format: `CZ` + 8-10 digit number (without `CZ` prefix in XML)
- Example: `12345678` (not `CZ12345678`)
- IČO (company ID): 8 digits, may have leading zeros

### Financial Office Codes (c_ufo)
Common codes:
- 451 = Praha 1
- 452 = Praha 2
- ... (varies by district)

Lookup: https://adisepo.mfcr.cz/adistc/adis/idpr_pub/ufo/ufo_sezn.faces

## Form Type Selection Guide

| Situation | Form | Code |
|-----------|------|------|
| VAT registered, monthly/quarterly reporting | VAT Return | DPHDP3 |
| VAT registered, detailed transaction report | VAT Control Statement | DPHKH1 |
| Individual with any income | Personal Income Tax | DPFDP7 |
| Corporation/company | Corporate Tax | DPPDP9 |

## Income Classification (Personal Tax - DPFDP7)

### Section 6 (§6) - Employment Income
- Regular employment (zaměstnání)
- Statutory body member fees
- DPČ/DPP agreements (dohody)

### Section 7 (§7) - Self-Employment (OSVČ)
- Trade license income (živnost)
- Freelance/contractor income
- Professional services
- Can use flat-rate expenses:
  - 80% for agriculture, crafts
  - 60% for trades (živnost)
  - 40% for other business (max 800,000 CZK)
  - 30% for rental of commercial property (max 600,000 CZK)

### Section 8 (§8) - Capital Income
- Dividends (if not already taxed at source)
- Interest income
- **Investment gains from sale of securities**
- Cryptocurrency gains
- P2P lending income

**Important for investments:**
- Holding period > 3 years = tax exempt (for securities held before 2025)
- Holding period < 3 years = taxable
- Use FIFO method for cost basis
- 100,000 CZK annual exemption for securities sales (new rules from 2025)

### Section 9 (§9) - Rental Income
- Property rental
- Can use flat-rate 30% expenses (max 600,000 CZK)
- Or actual documented expenses

### Section 10 (§10) - Other Income
- Occasional activities
- Prizes and winnings
- Sale of property (if not exempt)
- Other non-categorized income

## Tax Rates (2024/2025)

### Personal Income Tax
- 15% on income up to 36× average wage (~1.5M CZK)
- 23% on income above that threshold

### Corporate Tax
- 21% standard rate (increasing to 22% in 2025)

### VAT Rates
- 21% standard rate
- 12% reduced rate (food, some services)
- 0% exempt supplies

## XML Structure Rules

### Root Element
Always wrap in `<Pisemnost>`:
```xml
<Pisemnost nazevSW="AppName" verzeSW="1.0">
  <FORM_TYPE verzePis="XX.XX">
    ...
  </FORM_TYPE>
</Pisemnost>
```

### Attribute Naming
- Use lowercase with underscores: `rok`, `mesic`, `c_ufo`
- Version format: `verzePis="XX.XX"`

### Empty vs Zero Values
- Omit empty/unused elements
- Use `0` for zero amounts, not empty string
- Don't include optional elements unless relevant

### Date Formats
- In XML attributes: `DD.MM.YYYY`
- Example: `dat_nar="15.03.1985"`

## Validation Workflow

1. **Local XSD validation** (fast, offline):
   ```bash
   just validate your_file.xml
   ```

2. **EPO API test validation** (comprehensive):
   ```bash
   just test-epo your_file.xml
   ```

3. **Review errors and fix**

4. **Open in browser** for final review:
   ```bash
   just open-form your_file.xml
   ```

## Common Errors and Fixes

| Error Code | Meaning | Fix |
|------------|---------|-----|
| `CHYBA_DIC` | Invalid DIČ | Check format, remove CZ prefix |
| `CHYBA_UFO` | Invalid office code | Lookup correct c_ufo |
| `CHYBA_OBDOBI` | Period mismatch | Check rok/mesic/ctvrt values |
| `ZAOKROUHLENI` | Rounding error | Amounts must be integers |

## Data Sources to Request from User

When filling taxes, ask user for:

### For Personal Tax (DPFDP7)
- [ ] Employment income certificates (Potvrzení o zdanitelných příjmech)
- [ ] Self-employment income/expense records
- [ ] Investment transaction history (broker statements)
- [ ] Dividend statements
- [ ] Rental income records
- [ ] Loan interest certificates (for deductions)
- [ ] Pension contribution statements
- [ ] Life insurance contribution statements
- [ ] Charity donation receipts

### For VAT (DPHDP3)
- [ ] Sales register/invoices issued
- [ ] Purchase register/invoices received
- [ ] EU transaction records
- [ ] Reverse charge records

## Deductions and Credits (DPFDP7)

### Standard Deduction (Sleva na dani)
- Basic taxpayer: 30,840 CZK
- Spouse (income < 68,000 CZK): 24,840 CZK
- Child: 15,204 CZK (1st), 22,320 CZK (2nd), 27,840 CZK (3rd+)
- Student: 4,020 CZK
- Disability: varies

### Itemized Deductions (Nezdanitelná část)
- Mortgage interest: up to 150,000 CZK (300,000 pre-2021 loans)
- Pension contributions: up to 24,000 CZK (amount above 1,000/month)
- Life insurance: up to 24,000 CZK
- Charity: up to 15% of tax base

## Investment Taxation Rules

### Securities (stocks, ETFs, bonds)
1. **Time test (3 years)**: Exempt if held > 3 years
2. **Annual exemption**: 100,000 CZK per year (from 2025)
3. **Cost basis**: FIFO or weighted average
4. **Currency conversion**: ČNB rate on transaction date

### Dividends
- Czech dividends: 15% withheld at source (usually final)
- Foreign dividends: Include in Section 8, credit for foreign tax

### Cryptocurrency
- Treated as other income (Section 10)
- Each trade is taxable event
- Use FIFO for cost basis
- No time test exemption

## File Naming Conventions

Recommended format:
```
FORM_YEAR_PERIOD_VERSION.xml
```

Examples:
- `DPHDP3_2024_12_v1.xml` - VAT return for December 2024
- `DPFDP7_2024_annual_v1.xml` - Personal tax for 2024
- `DPHKH1_2024_Q4_v1.xml` - VAT control Q4 2024

## Checklist Before Submission

- [ ] All amounts in CZK (integers)
- [ ] DIČ format correct (no CZ prefix)
- [ ] c_ufo (financial office) code correct
- [ ] Period (rok/mesic/ctvrt) matches declaration
- [ ] Local XSD validation passes
- [ ] EPO test validation passes
- [ ] Cross-check totals match source documents
- [ ] Deductions have supporting documents
