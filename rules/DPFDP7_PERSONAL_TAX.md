# Personal Income Tax (DPFDP7) - Filing Guide

This document provides detailed rules for filling Czech personal income tax returns.

## Form Overview

**DPFDP7** is used for annual personal income tax returns starting from tax year 2024.

Schema: `dpfdp7_epo2.xsd`
API validation: `just test-epo your_file.xml`

## XML Structure

```xml
<?xml version="1.0" encoding="UTF-8"?>
<Pisemnost nazevSW="czech-tax-tools" verzeSW="0.1.0">
  <DPFDP7 verzePis="01.01">
    <VetaD />     <!-- Declaration header -->
    <VetaP />     <!-- Personal info -->
    <VetaB />     <!-- Employment income (§6) -->
    <VetaC />     <!-- Self-employment (§7) -->
    <VetaD2 />    <!-- Capital income (§8) -->
    <VetaE />     <!-- Rental income (§9) -->
    <VetaF />     <!-- Other income (§10) -->
    <VetaZd />    <!-- Tax calculation -->
    <VetaNz />    <!-- Tax-free items (deductions) -->
    <VetaSl />    <!-- Tax credits -->
    <Prilohy />   <!-- Attachments -->
  </DPFDP7>
</Pisemnost>
```

## Section Details

### VetaD - Declaration Header

```xml
<VetaD
  rok="2024"           <!-- Tax year -->
  typ_dapdpf="B"       <!-- B=regular, O=corrective, D=supplementary -->
  p_dan="A"            <!-- A=yes tax obligation, N=no -->
  kc_por=""            <!-- Prior refund (if applicable) -->
/>
```

### VetaP - Personal Identification

```xml
<VetaP
  dic="1234567890"           <!-- Tax ID (without CZ prefix) -->
  c_ufo="451"                <!-- Financial office code -->
  c_pracufo="2000"           <!-- Workplace code -->
  prijmeni="Novák"           <!-- Last name -->
  jmeno="Jan"                <!-- First name -->
  dat_nar="15.03.1985"       <!-- Birth date DD.MM.YYYY -->
  obc="CZ"                   <!-- Citizenship ISO code -->
  ulice="Hlavní"             <!-- Street -->
  c_pop="123"                <!-- House number -->
  obec="Praha"               <!-- City -->
  psc="11000"                <!-- Postal code -->
  stat="CZ"                  <!-- Country -->
  email="jan@example.com"    <!-- Email -->
  telefon="+420123456789"    <!-- Phone -->
/>
```

### VetaB - Employment Income (§6)

For income from employment, DPČ, DPP agreements.

```xml
<VetaB
  p_pr6="A"                  <!-- A=has §6 income -->
  pr6="500000"               <!-- Gross income -->
  pr6_poj="67500"            <!-- Social/health insurance paid -->
  pr6_dan="75000"            <!-- Tax withheld by employer -->
  pr6_sl="30840"             <!-- Credits applied by employer -->
/>
```

**Data source:** Potvrzení o zdanitelných příjmech (employer certificate)

### VetaC - Self-Employment Income (§7 - OSVČ)

For trade license, freelance, professional income.

```xml
<VetaC
  p_pr7="A"                  <!-- A=has §7 income -->
  pr7="1000000"              <!-- Gross revenue -->
  pr7_vyd="600000"           <!-- Expenses (actual or flat-rate) -->
  pr7_zisk="400000"          <!-- Profit (pr7 - pr7_vyd) -->
  pr7_pau="A"                <!-- A=using flat-rate expenses -->
  pr7_pau_pr="60"            <!-- Flat-rate percentage -->
  pr7_poj_soc="0"            <!-- Social insurance (self-paid) -->
  pr7_poj_zdr="0"            <!-- Health insurance (self-paid) -->
/>
```

**Flat-rate expense options:**
- 80% - agriculture, forestry, crafts (max 1,600,000 CZK)
- 60% - trades/živnost (max 1,200,000 CZK)
- 40% - other business (max 800,000 CZK)
- 30% - rental (max 600,000 CZK)

### VetaD2 - Capital Income (§8) - Investments

**This is the key section for investment income.**

```xml
<VetaD2
  p_pr8="A"                  <!-- A=has §8 income -->
  pr8="150000"               <!-- Total §8 income -->
  pr8_vyd="50000"            <!-- Expenses (cost basis for sold securities) -->
  pr8_zisk="100000"          <!-- Profit -->
/>
```

#### Investment Income Types to Include:

1. **Sale of securities (held < 3 years)**
   - Calculate: Sale price - Purchase price - Fees
   - Convert foreign currency using ČNB rate on sale date

2. **Dividends (foreign, not withheld at source)**
   - Include gross amount
   - Can credit foreign tax paid (VetaPz section)

3. **Interest income (if not already taxed)**
   - P2P lending interest
   - Foreign bond interest

4. **Cryptocurrency sales**
   - Each trade is taxable
   - Cost basis = purchase price + fees

#### Exempt from §8 (don't include):
- Securities held > 3 years (time test)
- Annual sales < 100,000 CZK (from 2025 rules)
- Czech dividends (15% withheld = final tax)

### VetaE - Rental Income (§9)

```xml
<VetaE
  p_pr9="A"                  <!-- A=has §9 income -->
  pr9="240000"               <!-- Gross rental income -->
  pr9_vyd="72000"            <!-- Expenses (30% flat or actual) -->
  pr9_zisk="168000"          <!-- Net rental income -->
  pr9_pau="A"                <!-- A=using flat-rate -->
/>
```

### VetaF - Other Income (§10)

```xml
<VetaF
  p_pr10="A"                 <!-- A=has §10 income -->
  pr10="50000"               <!-- Gross other income -->
  pr10_vyd="10000"           <!-- Related expenses -->
  pr10_zisk="40000"          <!-- Net profit -->
/>
```

Include: Occasional sales, prizes, one-time activities

### VetaZd - Tax Calculation

```xml
<VetaZd
  zd="1000000"               <!-- Total tax base -->
  dan="150000"               <!-- Tax before credits (15%/23%) -->
  sleva="55080"              <!-- Total credits -->
  dan_po_sleve="94920"       <!-- Tax after credits -->
  zaplaceno="75000"          <!-- Already paid (withholding) -->
  doplatek="19920"           <!-- To pay (or negative=refund) -->
/>
```

### VetaNz - Tax-Free Deductions

```xml
<VetaNz
  nz_urok="50000"            <!-- Mortgage interest (max 150k) -->
  nz_penz="24000"            <!-- Pension contributions -->
  nz_ziv="24000"             <!-- Life insurance -->
  nz_dar="15000"             <!-- Charitable donations -->
  nz_celkem="113000"         <!-- Total deductions -->
/>
```

### VetaSl - Tax Credits

```xml
<VetaSl
  sl_pop="30840"             <!-- Basic taxpayer credit -->
  sl_manz="24840"            <!-- Spouse credit -->
  sl_stud="4020"             <!-- Student credit -->
  sl_dite1="15204"           <!-- 1st child credit -->
  sl_dite2="22320"           <!-- 2nd child credit -->
  sl_celkem="97224"          <!-- Total credits -->
/>
```

## Investment Calculation Examples

### Example 1: Stock Sale (< 3 years)

**Scenario:** Bought 100 shares of AAPL at $150, sold at $180 after 2 years.

```
Purchase: 100 × $150 = $15,000
Sale: 100 × $180 = $18,000
Profit (USD): $3,000

ČNB rate on sale date: 22.50 CZK/USD
Profit (CZK): $3,000 × 22.50 = 67,500 CZK
```

Include in VetaD2:
```xml
<VetaD2
  p_pr8="A"
  pr8="405000"    <!-- Sale proceeds in CZK -->
  pr8_vyd="337500" <!-- Cost basis in CZK -->
  pr8_zisk="67500" <!-- Profit -->
/>
```

### Example 2: Foreign Dividends

**Scenario:** Received €500 dividends from EU company, 15% tax withheld abroad.

```
Gross dividend: €500 × 25.00 (ČNB rate) = 12,500 CZK
Foreign tax: €75 × 25.00 = 1,875 CZK

Include gross in income, credit foreign tax in VetaPz
```

### Example 3: Crypto Sale

**Scenario:** Bought 1 BTC at 400,000 CZK, sold at 600,000 CZK

```
Sale: 600,000 CZK
Cost basis: 400,000 CZK
Profit: 200,000 CZK

Goes in VetaF (§10 - Other income)
```

```xml
<VetaF
  p_pr10="A"
  pr10="600000"
  pr10_vyd="400000"
  pr10_zisk="200000"
/>
```

## Mortgage Interest Deduction

Requirements for deduction:
1. Loan for housing needs (purchase, construction, renovation)
2. Lender registered in Czech banking system
3. Maximum 150,000 CZK per year (300,000 for pre-2021 loans)
4. Property must be your primary residence

**Data needed:** Annual interest certificate from bank

```xml
<VetaNz nz_urok="120000" />  <!-- Interest paid during year -->
```

## Pension Contribution Deduction

Requirements:
1. Supplementary pension insurance (III. pillar)
2. Only amount exceeding 1,000 CZK/month is deductible
3. Maximum deduction: 24,000 CZK

**Calculation:**
```
Annual contributions: 36,000 CZK
Minimum threshold: 12,000 CZK (1,000 × 12)
Deductible: 36,000 - 12,000 = 24,000 CZK
```

```xml
<VetaNz nz_penz="24000" />
```

## Required Attachments

Depending on income types, attach:

1. **Employment** - Employer certificates (Potvrzení)
2. **Investments** - Broker statements (optional but recommended)
3. **Mortgage** - Bank interest certificate
4. **Pension** - Contribution statement
5. **Donations** - Confirmation receipts

Attachments go in `<Prilohy>` section, base64 encoded:

```xml
<Prilohy>
  <ObecnaPriloha
    cislo="1"
    nazev="Broker Statement 2024"
    jm_souboru="broker_2024.pdf"
    kodovani="base64"
  >
    [base64 content]
  </ObecnaPriloha>
</Prilohy>
```

## Validation Checklist

Before submitting DPFDP7:

- [ ] DIČ format correct
- [ ] All monetary values are integers
- [ ] Section totals match declared income
- [ ] Tax calculation matches (15%/23% thresholds)
- [ ] Credits don't exceed calculated tax
- [ ] Foreign income properly converted
- [ ] Deductions have supporting documents
- [ ] XSD validation passes
- [ ] EPO test validation passes
