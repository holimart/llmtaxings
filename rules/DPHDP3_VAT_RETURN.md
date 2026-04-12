# VAT Return (DPHDP3) - Filing Guide

Comprehensive guide for Czech VAT (DPH) returns.

## Form Overview

**DPHDP3** is the standard VAT return form filed monthly or quarterly.

Schema: `dphdp3_epo2.xsd`
Deadline: 25th day of month following the period

## Who Must File

- VAT-registered entities (plátci DPH)
- Mandatory if annual revenue > 2,000,000 CZK
- Voluntary registration possible

## Filing Frequency

| Taxpayer Type | Frequency |
|--------------|-----------|
| Annual revenue > 10M CZK | Monthly |
| Annual revenue < 10M CZK | Quarterly (can opt for monthly) |
| New registrants | Monthly first year |

## VAT Rates (2024)

| Rate | Applies To |
|------|------------|
| 21% | Standard (most goods/services) |
| 12% | Reduced (food, books, some services) |
| 0% | Exempt with credit (exports, intra-EU) |
| Exempt | Financial services, insurance, healthcare |

## XML Structure

```xml
<?xml version="1.0" encoding="UTF-8"?>
<Pisemnost nazevSW="czech-tax-tools" verzeSW="0.1.0">
  <DPHDP3 verzePis="03.01">
    <VetaD />     <!-- Declaration header -->
    <VetaP />     <!-- Taxpayer info -->
    <Veta1 />     <!-- Output VAT - domestic sales -->
    <Veta2 />     <!-- Supplies outside CZ -->
    <Veta3 />     <!-- Additional data -->
    <Veta4 />     <!-- Input VAT - purchases -->
    <Veta5 />     <!-- Special regimes -->
    <Veta6 />     <!-- Summary and payment -->
    <Prilohy />   <!-- Attachments (optional) -->
  </DPHDP3>
</Pisemnost>
```

## Section Details

### VetaD - Declaration Header

```xml
<VetaD
  rok="2024"              <!-- Year -->
  mesic="12"              <!-- Month (1-12) or empty if quarterly -->
  ctvrt="4"               <!-- Quarter (1-4) if quarterly filer -->
  dapdph_forma="B"        <!-- B=regular, O=corrective, D=supplementary -->
  typ_platce="P"          <!-- P=standard, I=identified person -->
/>
```

**Declaration types:**
- `B` - Regular (řádné)
- `O` - Corrective (opravné) - before deadline
- `D` - Supplementary (dodatečné) - after deadline

### VetaP - Taxpayer Information

```xml
<VetaP
  dic="12345678"          <!-- Tax ID (without CZ) -->
  c_ufo="451"             <!-- Financial office code -->
  typ_ds="P"              <!-- P=legal entity, F=individual -->
  nazev="Company s.r.o."  <!-- Company name -->
  ulice="Hlavní"          <!-- Street -->
  c_pop="123"             <!-- House number -->
  obec="Praha"            <!-- City -->
  psc="11000"             <!-- Postal code -->
  email="vat@company.cz"  <!-- Contact email -->
/>
```

### Veta1 - Output VAT (Sales)

```xml
<Veta1
  obrat23="1000000"       <!-- Sales at 21% (tax base) -->
  dan23="210000"          <!-- VAT at 21% -->
  obrat5="500000"         <!-- Sales at 12% (tax base) -->
  dan5="60000"            <!-- VAT at 12% -->
  pln_rez_pren="0"        <!-- Reverse charge received -->
  dan_pzb23="0"           <!-- Intra-EU acquisitions 21% -->
  dan_pzb5="0"            <!-- Intra-EU acquisitions 12% -->
/>
```

### Veta2 - Supplies Outside CZ

```xml
<Veta2
  pln_vyvoz="200000"      <!-- Exports (0% with credit) -->
  dod_zb="150000"         <!-- Intra-EU deliveries (0%) -->
  tri_obchod="0"          <!-- Triangular operations -->
  sluz_mimo="50000"       <!-- Services outside CZ -->
  pln_ost="0"             <!-- Other supplies -->
/>
```

### Veta4 - Input VAT (Purchases)

```xml
<Veta4
  odp_tuz23_pln="150000"  <!-- Domestic purchases 21% - full deduction -->
  odp_tuz5_pln="30000"    <!-- Domestic purchases 12% - full deduction -->
  odp_tuz23_kr="0"        <!-- Domestic purchases 21% - partial -->
  odp_tuz5_kr="0"         <!-- Domestic purchases 12% - partial -->
  odp_pzb23="0"           <!-- Intra-EU acquisitions 21% -->
  odp_pzb5="0"            <!-- Intra-EU acquisitions 12% -->
  odp_rez_pren="0"        <!-- Reverse charge -->
  odp_dov23="5000"        <!-- Imports 21% -->
  odp_dov5="0"            <!-- Imports 12% -->
  koef=""                 <!-- Pro-rata coefficient -->
/>
```

### Veta6 - Summary

```xml
<Veta6
  dan_zocelk="270000"     <!-- Total output VAT -->
  odp_zocelk="185000"     <!-- Total input VAT -->
  dano="85000"            <!-- VAT to pay (positive) or refund (negative) -->
  odp_narok=""            <!-- Claimed refund (if applicable) -->
/>
```

## Calculation Logic

### Output VAT (What you charge customers)
```
Row 1:  Sales 21% base × 21% = VAT
Row 2:  Sales 12% base × 12% = VAT
Row 3:  Intra-EU acquisitions × rate = VAT (self-assessed)
...
Total output VAT = Sum of all output rows
```

### Input VAT (What you can deduct)
```
Row 40: Domestic purchases 21% × 21% = deductible VAT
Row 41: Domestic purchases 12% × 12% = deductible VAT
Row 43: Intra-EU acquisitions = deductible (mirrors output)
Row 44: Imports = deductible VAT
...
Total input VAT = Sum of all deduction rows
```

### Net Position
```
dan_zocelk - odp_zocelk = dano

If positive: You owe VAT
If negative: You can claim refund
```

## Special Regimes

### Reverse Charge (Přenesená daňová povinnost)

For certain goods/services, recipient self-assesses VAT:

**Applies to:**
- Construction services
- Scrap metal
- Electronics (over thresholds)
- Emissions allowances

**Reporting:**
- Supplier: Reports in Veta2 (no VAT charged)
- Recipient: Reports output AND input VAT (net zero)

### Intra-EU Transactions

**Sales to EU (Dodání zboží):**
- 0% rate if valid customer VAT ID
- Report in Veta2, row dod_zb
- Must have proof of transport

**Purchases from EU (Pořízení zboží):**
- Self-assess VAT at Czech rate
- Report output in Veta1 (dan_pzb)
- Claim input in Veta4 (odp_pzb)

### Imports from Non-EU

- Pay VAT to customs
- Claim back in Veta4 (odp_dov)

## VAT Control Statement (DPHKH1)

Filed alongside DPHDP3, contains transaction details:

| Section | Content |
|---------|---------|
| A.1 | Sales over 10,000 CZK with VAT ID |
| A.2 | Sales with reverse charge |
| A.4 | Sales over 10,000 CZK to individuals |
| A.5 | Other sales |
| B.1 | Purchases over 10,000 CZK |
| B.2 | Purchases with reverse charge received |
| B.3 | Other purchases |

## Example: Monthly VAT Return

**Scenario:** December 2024

**Sales:**
- Domestic (21%): 500,000 CZK base
- Domestic (12%): 100,000 CZK base
- Export: 50,000 CZK

**Purchases:**
- Domestic (21%): 200,000 CZK base
- Domestic (12%): 30,000 CZK base

**Calculation:**
```
Output VAT:
  500,000 × 21% = 105,000
  100,000 × 12% =  12,000
  ----------------------
  Total output: 117,000 CZK

Input VAT:
  200,000 × 21% =  42,000
   30,000 × 12% =   3,600
  ----------------------
  Total input:   45,600 CZK

VAT to pay: 117,000 - 45,600 = 71,400 CZK
```

**XML:**
```xml
<Veta1
  obrat23="500000"
  dan23="105000"
  obrat5="100000"
  dan5="12000"
/>
<Veta2
  pln_vyvoz="50000"
/>
<Veta4
  odp_tuz23_pln="42000"
  odp_tuz5_pln="3600"
/>
<Veta6
  dan_zocelk="117000"
  odp_zocelk="45600"
  dano="71400"
/>
```

## Pro-Rata Deduction

If you have both taxable and exempt sales, you can only deduct proportionally:

```
Coefficient = Taxable supplies / Total supplies

Input VAT deductible = Total input × Coefficient
```

Report coefficient in Veta4 `koef` attribute.

## Common Errors

| Error | Fix |
|-------|-----|
| Math doesn't add up | Verify: base × rate = tax |
| Missing DPHKH1 | Must file control statement too |
| Wrong period | Check rok/mesic/ctvrt values |
| Invalid DIČ | Remove CZ prefix |
| Rounding errors | Amounts must be integers |

## Validation Workflow

1. Calculate totals and verify math
2. Generate XML
3. Validate locally:
   ```bash
   just validate vat_return.xml
   ```
4. Test with EPO:
   ```bash
   just test-epo vat_return.xml
   ```
5. Open in browser to review:
   ```bash
   just open-form vat_return.xml
   ```

## Filing Checklist

- [ ] Verify period (year/month or quarter)
- [ ] All sales invoices included
- [ ] All purchase invoices with VAT
- [ ] Intra-EU transactions properly classified
- [ ] Reverse charge correctly applied
- [ ] Math verified (base × rate = tax)
- [ ] Control statement (DPHKH1) prepared
- [ ] Local validation passes
- [ ] EPO test validation passes
- [ ] Filed by 25th of following month
