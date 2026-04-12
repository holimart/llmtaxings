# Mortgage & Pension Deductions Guide

Tax deductions for housing loans and retirement savings in Czech Republic.

## Mortgage Interest Deduction (§15 odst. 3)

### Eligibility Requirements

1. **Loan purpose**: Housing needs
   - Purchase of property
   - Construction
   - Renovation/reconstruction
   - Refinancing eligible existing loan

2. **Property use**: Must be your primary residence
   - Or spouse's/dependent's residence
   - Must live there during the tax year

3. **Lender**: Registered in Czech banking system
   - Banks, building societies
   - Includes foreign branches in CZ

### Deduction Limits

| Loan Originated | Annual Limit |
|-----------------|--------------|
| Before 2021 | 300,000 CZK |
| 2021 and later | 150,000 CZK |

**Note:** Limit is per household (all loans combined).

### What to Report

The **interest paid** during the tax year (not principal).

**Example:**
```
Monthly payment: 15,000 CZK
  - Principal: 8,000 CZK
  - Interest: 7,000 CZK

Annual interest paid: 7,000 × 12 = 84,000 CZK
Deductible: 84,000 CZK (under limit)
```

### Required Documentation

1. **Loan agreement** - shows purpose, property
2. **Annual interest certificate** from bank
   - Called "Potvrzení o zaplacených úrocích"
   - Banks issue in January/February
3. **Property ownership proof** - extract from cadastre

### XML Reporting (VetaNz)

```xml
<VetaNz
  nz_urok="84000"          <!-- Interest paid -->
  nz_urok_max="150000"     <!-- Applicable limit -->
/>
```

### Multiple Properties / Loans

If you have multiple loans:
- Combine all interest paid
- Apply single limit (150k or 300k)
- Document each loan separately

### Joint Ownership

For jointly owned property:
- Each owner can claim proportional share
- Or one owner claims full amount
- Total cannot exceed limit

## Pension Contribution Deduction (§15 odst. 5)

### Eligible Products

1. **Supplementary pension insurance** (Doplňkové penzijní spoření - III. pillar)
2. **Pension insurance with state contribution**
3. **Long-term investment product** (from 2024)

### Calculation

Only contributions **exceeding 1,000 CZK/month** are deductible:

```
Annual contributions: 36,000 CZK
Monthly average: 3,000 CZK
Deductible monthly: 3,000 - 1,000 = 2,000 CZK
Annual deduction: 2,000 × 12 = 24,000 CZK
```

**Maximum deduction: 24,000 CZK**

### Optimal Contribution

To maximize deduction:
- Contribute at least 3,000 CZK/month
- This gives full 24,000 CZK deduction
- Plus state contribution on first 1,000 CZK

### Required Documentation

- **Annual statement** from pension company
- Shows contributions by month
- Called "Potvrzení o příspěvcích"

### XML Reporting

```xml
<VetaNz
  nz_penz="24000"          <!-- Deductible amount -->
/>
```

## Life Insurance Deduction (§15 odst. 6)

### Eligibility

1. **Contract term**: At least 60 months
2. **Payout age**: Minimum 60 years
3. **Beneficiary restrictions**: Limited withdrawal before maturity

### Limits

- Maximum deduction: **24,000 CZK annually**
- Applies to premiums paid (not investment returns)

### Clawback Rule

If contract terminated early:
- Must repay deductions claimed
- Include in income for year of termination

### XML Reporting

```xml
<VetaNz
  nz_ziv="18000"           <!-- Life insurance premiums -->
/>
```

## Charitable Donations (§15 odst. 1)

### Eligible Recipients

- Registered Czech charities (NGOs)
- Public benefit organizations
- Science, education, culture organizations
- Healthcare facilities
- Political parties (limited)

### Limits

| Type | Minimum | Maximum |
|------|---------|---------|
| Cash/assets | 1,000 CZK or 2% of base | 15% of tax base |
| Blood donation | 3,000 CZK per donation | 15% of tax base |

### Documentation

- Confirmation from recipient organization
- Shows amount, date, purpose
- Must be received during tax year

### XML Reporting

```xml
<VetaNz
  nz_dar="15000"           <!-- Total donations -->
/>
```

## Combined Example

**Taxpayer situation:**
- Mortgage interest paid: 95,000 CZK
- Pension contributions: 42,000 CZK (3,500 CZK/month)
- Life insurance premiums: 15,000 CZK
- Charitable donations: 10,000 CZK

**Calculations:**
```
Mortgage interest: 95,000 CZK (under 150k limit)

Pension:
  42,000 total - 12,000 threshold = 30,000
  Max deduction: 24,000 CZK

Life insurance: 15,000 CZK (under 24k limit)

Donations: 10,000 CZK (under 15% limit assumed)

Total deductions: 95,000 + 24,000 + 15,000 + 10,000 = 144,000 CZK
```

**Tax impact:**
```
Tax base before deductions: 800,000 CZK
After deductions: 656,000 CZK
Tax saved (15%): 21,600 CZK
```

**XML:**
```xml
<VetaNz
  nz_urok="95000"
  nz_penz="24000"
  nz_ziv="15000"
  nz_dar="10000"
  nz_celkem="144000"
/>
```

## Student Loan Interest

**Note:** Czech tax law does NOT allow deduction for student loan interest (unlike some other countries).

## Tax-Advantaged Accounts

### Long-Term Investment Product (DIP)

From 2024, investments in qualified products:
- Maximum deduction: 48,000 CZK annually
- Must hold for at least 10 years (or until retirement age 60)
- Includes stocks, ETFs, bonds through qualified accounts

## Checklist for Deductions

Before filing, gather:

- [ ] Bank's annual interest certificate
- [ ] Property ownership documentation
- [ ] Pension company annual statement
- [ ] Life insurance contribution statement
- [ ] Charity donation receipts
- [ ] DIP (long-term investment) statements

Verify:

- [ ] Interest certificate matches bank statements
- [ ] Pension contributions exceed monthly threshold
- [ ] Life insurance contract meets requirements
- [ ] Donation receipts from registered organizations

## Common Mistakes

1. **Claiming principal** instead of interest
2. **Exceeding limits** without adjustment
3. **Missing documentation** from providers
4. **Rental property** claiming mortgage (not primary residence)
5. **Pension threshold** forgotten (1,000 CZK/month)
