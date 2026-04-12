---
name: build-dpfdp7
description: Build a DPFDP7 personal income tax return XML from a source-map.md source-document mapping. Resolves open issues, derives YAML input, generates the XML, validates it (XSD + EPO), and diffs it against the prior year return to confirm only expected values changed. Use after /map-tax-docs has been run on the source documents.
argument-hint: <path-to-source-map.md>
---

# build-dpfdp7

Full pipeline from mapped tax documents to validated DPFDP7 XML.

## Invocation

```
/build-dpfdp7 examples-cases-data/txtified/2025-2026/source-map.md
```

If no path is given, look for `source-map.md` in the current directory or ask.

---

## Step-by-step procedure

### 1. Read source-map.md

Read the full file. Extract:
- Tax year, taxpayer identity (DIC, name, address).
- All income categories with CZK/EUR amounts.
- All §15 deductions.
- Children data.
- Outstanding issues (the `Issues / Missing documents` table).
- Any existing `Issue Resolutions` section (partial prior work).

### 2. Resolve outstanding issues

Work through every unresolved ❓ or ⚠️ issue. Common categories:

#### EUR → CZK rate
Use the MF unified annual rate (jednotný kurz). Fetch from BusinessInfo or MF/GFŘ:
```
https://www.businessinfo.cz/clanky/jednotne-kurzy-cizich-men-za-zdanovaci-obdobi-<YEAR>/
```
The rate for 2025 is **24.66 CZK/EUR**. For other years fetch it fresh.

Calculate converted amounts for every EUR-denominated item:
- Mintos / Twino gross interest, WHT
- Crypto gain (§7)
- DIP investment amount

#### Password-protected PDFs
Try passwords in order: full birth number, last 4 digits, DOB (DDMMYYYY). Use qpdf or TxtifyOptions(pdf_password=...) to decrypt, then run textify again.

```python
source .venv/bin/activate && python -c "
from textify.txtify import _process_one_file, TxtifyOptions
import threading
from pathlib import Path
opts = TxtifyOptions(pdf_password='<password>')
_process_one_file(src=Path('<src>'), src_root=Path('<src>').parent,
    dst_root=Path('<dst_dir>'), rel=Path('<filename>'),
    opts=opts, cache=None, failures=[], failures_lock=threading.Lock())
"
```

#### Missing documents confirmed absent
If the user states a document was not needed (e.g. "no options were exercised"), record as ✅ resolved.

#### DIP combined cap (§15 odst. 5a)
DIP deductible = min(DIP in CZK, 48,000 − pension_override_deductible).
The generator does NOT apply this cap automatically — you must provide the pre-capped amount.

#### §34 loss carryover
Available = original_loss − previously_applied.
Eligible base = §7 ZD + §8 ZD + §10 ZD (NOT §6).
Recommend: apply min(available, eligible_base) to zero out §7+§8+§10.
Save remaining for the next year (only if still within the 5-year window from origin_year).

#### Address
Use the address on the ELDP or Allianz certificate (the employer-registered one), which matches ČR official records. For this taxpayer: **Nepomucká 189/35, 326 00 Plzeň**.

### 3. Update source-map.md

- Mark each resolved issue ✅ in the issues table.
- Add or extend the `## Issue Resolutions` section with:
  - EUR conversion table (all sources, rate used, CZK amounts).
  - §7 ZD calculation (income × flat-rate share).
  - §8 ZD per source.
  - §10 ZD per source (income − expenses).
  - §15 deductions summary table.
  - §34 carryover recommendation.
  - Any per-item resolutions (options, Trinity Bank, address, etc.).

### 4. Compare with prior year

Find the prior year's `source-map.md` (e.g. `examples-cases-data/txtified/2024-2025/source-map.md`) and the prior year YAML (`data/test_<YEAR-1>.yaml`).

Check for items present in the prior year that are absent in the current year:
- Savings account interest (Trinity Bank or similar) — taxed at source, not declarable, but confirm statement exists.
- Second employer that ended — confirm no PZP needed.
- Vested options from terminated employment — confirm no exercise events.
- Unemployment period — confirm absent if no such period.
- Any §34 carryover amounts — track origin year expiry.

Document the comparison in source-map.md under `## Comparison with prior year`.

### 5. Build the YAML input file

Write `data/test_<YEAR>.yaml`. Use `data/test_<YEAR-1>.yaml` as the structural template.

Key fields:

```yaml
meta:
  tax_year: <YEAR>
  form_type: "B"          # B = has Annex 2 (investments); A = employment only

taxpayer:
  dic: "<birth_number>"   # without CZ prefix
  c_ufo: "454"            # FÚ Plzeň
  c_pracufo: "2301"
  # ... name, address fields

employment:
  - employer: "<name>"
    income: <int>
    tax_withheld: <int>
    credits_applied: 0    # 0 unless employer did annual settlement (§38ch)

self_employment:
  active: true/false
  nace_code: "649920"     # crypto: 649920
  income_czk: <int>       # gross income in CZK (after EUR conversion)
  expense_method: "flat"
  flat_rate_pct: 60

capital_income:           # §8: P2P interest, dividends
  active: true/false
  items:
    - source: "Mintos"
      income_czk: <int>   # GROSS (pre-WHT)
      foreign_tax_czk: <int>
      country_code: "LV"

other_income:             # §10: securities (D), other (F)
  active: true/false
  items:
    - source: "DEGIRO"
      type_code: "D"
      income_czk: <int>   # gross sales proceeds
      expenses_czk: <int> # FIFO cost + transaction fees

loss_carryover:
  active: true/false
  origin_year: <int>
  original_loss: <int>
  previously_applied: <int>   # cumulative across all prior years
  apply_this_year: <int>      # eligible base (§7+§8+§10 ZD)

deductions:
  pension:
    active: true
    total_contributions: <int>
    override_deductible: <int>   # from provider certificate
  mortgage_interest:
    active: true/false
    interest_paid: <int>
    loan_year: <int>             # determines 150k vs 300k cap
  dip:
    active: true/false
    amount: <int>                # PRE-CAPPED (48000 − pension_override)

children:
  - first_name: "..."
    birth_number: "..."          # without slash
    months_1st_child: 12        # per PZP slot assignment
    months_2nd_child: 0
```

**Important: §8 income must be GROSS (pre-WHT).** The generator declares gross and claims §38f credit separately. Do not subtract WHT from income.

**Important: DIP amount must be pre-capped** at `48000 − pension.override_deductible`.

**Children slot order**: follow the PZP (Potvrzení o zdanitelných příjmech) for the current year. Slot order may differ from prior year with no tax impact (total credit is the same), but must be consistent with employer records.

### 6. Generate the XML

```bash
source .venv/bin/activate && python -m czech_tax.cli generate dpfdp7 data/test_<YEAR>.yaml --audit
```

Review the Calculation Summary table printed to stdout. Verify:
- §6 ZD matches PZP gross income.
- §7 ZD = gross − flat expenses (floor the expenses first, then subtract).
- §8 ZD = sum of gross P2P income.
- §10 ZD = income − expenses per source, summed.
- Loss carryover applied = what you entered (≤ §7+§8+§10 ZD).
- Total §15 deductions = pension + mortgage + DIP.
- Final refund / additional payment is plausible.

If XSD validation fails, read the error, fix the YAML, and regenerate.

### 7. Validate: XSD + EPO

```bash
source .venv/bin/activate && python -m czech_tax.cli validate data/test_<YEAR>.xml
source .venv/bin/activate && python -m czech_tax.cli test-epo data/test_<YEAR>.xml
```

**Known benign EPO errors** (identical to prior year, do not block):
- `U přílohy "..." je vložený prázdný soubor` — attachment files are empty in test mode; real files provided at submission.
- `Kód klasifikace činnosti (CZ - NACE) není uveden v číselníku` — EPO test API rejects NACE 649920 (crypto trading); production filings via STORMWARE are accepted.
- `TEST_REZIM` informational — always present in test mode.

If EPO returns errors not seen in the prior year, investigate.

### 8. Diff against prior year XML

Regenerate the prior year XML from its YAML to get a clean baseline (same generator version):

```bash
source .venv/bin/activate && python -m czech_tax.cli generate dpfdp7 data/test_<YEAR-1>.yaml \
    --output /tmp/<YEAR-1>_regen.xml --no-validate
```

Then diff the two XMLs attribute-by-attribute:

```python
source .venv/bin/activate && python3 -c "
import xml.etree.ElementTree as ET

def extract_attrs(xml_path):
    tree = ET.parse(xml_path)
    root = tree.getroot()
    result = {}
    counters = {}
    for elem in root.iter():
        tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
        if elem.attrib:
            counters[tag] = counters.get(tag, 0) + 1
            key = f'{tag}[{counters[tag]}]' if counters[tag] > 1 else tag
            result[key] = dict(elem.attrib)
    return result

f_new = extract_attrs('data/test_<YEAR>.xml')
f_old = extract_attrs('/tmp/<YEAR-1>_regen.xml')
all_tags = sorted(set(f_new) | set(f_old))
for tag in all_tags:
    a_old = f_old.get(tag, {})
    a_new = f_new.get(tag, {})
    for k in sorted(set(a_old) | set(a_new)):
        v_old = a_old.get(k, '(absent)')
        v_new = a_new.get(k, '(absent)')
        if v_old != v_new:
            print(f'{tag}.{k:<35} {str(v_old):>20} -> {v_new}')
"
```

For every changed attribute, confirm it maps to a known change from source-map.md:

| XML attribute | Expected reason |
|---------------|----------------|
| `VetaD.rok` | Tax year increment |
| `VetaD.zdobd_od/do` | Period dates |
| `Vetab.*` | Employer(s) changed |
| `VetaO.kc_prij6` / `kc_zd6` | §6 income changed |
| `VetaA.*` | Children slots or names |
| `VetaT.*` | §7 crypto income changed |
| `VetaO.kc_zakldan8` | §8 P2P amounts changed |
| `VetaJ.*` / `VetaV.*` | §10 Zonky/DEGIRO changed |
| `VetaS.kc_op15_12` | Pension deductible changed |
| `VetaS.kc_op28_5` | Mortgage interest (new or changed) |
| `VetaS.kc_op15_inpr` | DIP deduction (new or changed) |
| `VetaS.kc_odcelk` | Total §15 deductions |
| `VetaM.*` | §34 carryover amounts |
| `VetaW.*` | §38f foreign tax credit |
| `VetaN.kc_preplatek` | Final refund |
| `PredepsanaPriloha.jm_souboru` | Attachment filenames |

Flag any changed attribute that cannot be explained by a known change. Investigate before signing off.

### 9. Confirm completion

Report to the user:
- YAML written to: `data/test_<YEAR>.yaml`
- XML written to: `data/test_<YEAR>.xml`
- Audit report at: `data/test_<YEAR>.audit.md`
- XSD validation: ✓ / ✗
- EPO validation: ✓ (known benign issues only) / ✗ (new issues)
- Diff vs prior year: N attributes changed, all accounted for / N unexpected changes flagged
- Final calculation: §X gross income, refund/payment amount

---

## Notes on Czech tax rules

### §7 self-employment flat expenses
`expenses = floor(income × flat_rate_pct / 100)` — floor the expenses first, then `ZD = income − expenses`. Do not floor the ZD itself.

### §8 capital income — foreign P2P
Declare GROSS income. WHT is credited via §38f (prostý zápočet, not full credit). The §38f ceiling often leaves some WHT uncreditable (especially for Latvian 25.5% WHT where Czech rate is 15%).

### §10 DEGIRO securities
DEGIRO annual reports already use MF unified rates for trades settled during the year. Use the CZK figures from the report directly. Transaction fees on closed positions are deductible as výdaje.

### §15 combined cap (2025)
`pension.override_deductible + dip.amount ≤ 48,000 CZK`. The generator does NOT enforce this — provide pre-capped DIP amount.

### §34 loss carryover expiry
Losses may be carried forward 5 years from the year they arose. A loss from 2021 expires after tax year 2026. Prefer applying the exact eligible base (§7+§8+§10 ZD) each year to preserve the remaining balance for the final year.

### Children credits (§35c)
- 1st child: 15,204 CZK/year
- 2nd child: 22,320 CZK/year
- 3rd+: 27,840 CZK/year
Slot order (1st/2nd) follows the PZP for the current year. Total credit is slot-independent when the same two children are claimed.

---

## Reference example

Completed for tax year 2025:
- YAML: `data/test_2025.yaml`
- XML: `data/test_2025.xml`
- Audit: `data/test_2025.audit.md`
- Prior year XML regenerated from: `data/test_2024.yaml`

All 56 changed XML attributes in the 2024→2025 diff were accounted for. EPO errors matched the 2024 pattern exactly.
