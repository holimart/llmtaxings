# DPFDP7 XML Generator — Build Notes

Built April 2026. Generator lives at `src/czech_tax/generator/`.

**Purpose:** Generate valid DPFDP7 personal income tax XML from a human-readable YAML file,
with verbose Czech law warnings, field-level documentation, and post-generation XSD + EPO
test validation.

---

## Architecture

Eight modules under `src/czech_tax/generator/`:

| Module | Role |
|--------|------|
| `schema.py` | Pydantic v2 input models for the YAML file |
| `calculator.py` | All tax arithmetic — `decimal.Decimal` throughout, no floats |
| `warnings.py` | 30 structured warnings W-601→W-4002 with § citations |
| `explainer.py` | `FIELD_DOCS` registry: 25 YAML paths → `FieldDoc` dataclass |
| `xml_builder.py` | lxml assembly of all Veta* XML elements |
| `engine.py` | Orchestrator: YAML→Pydantic→warnings→calc→XML→XSD self-check |
| `cli_cmd.py` | Typer sub-app: `cztax generate dpfdp7` |
| `__init__.py` | Package init |

Wired into main CLI via two lines in `src/czech_tax/cli.py`:
```python
from czech_tax.generator.cli_cmd import generator_app
app.add_typer(generator_app, name="generate")
```

Dependency added: `pyyaml>=6.0.3`.

---

## YAML input schema (top-level keys)

```yaml
meta:            # tax_year (int), form_type B/O/D, amendment_of (path or null)
taxpayer:        # dic, c_ufo, c_pracufo, prijmeni, jmeno, titul, address fields, email
employment:      # list — one per employer certificate
  - employer:    # free text label
    income:      # §6 gross income CZK (hrubá mzda)
    tax_withheld:# záloha na daň sražená zaměstnavatelem
    credits_applied: # slevy uplatněné zaměstnavatelem (e.g. sl_pop applied by employer)
self_employment: # active, nace_code, months, income_czk, expense_method (flat|actual),
                 # flat_rate_pct (80|60|40|30), actual_expenses_czk
capital_income:  # active; items list: source, type, income_czk, expenses_czk,
                 # foreign_tax_czk, country_code
other_income:    # active; items list: source, label, type_code (D=securities/F=other),
                 # income_czk, expenses_czk
loss_carryover:  # active, origin_year, original_loss, previously_applied, apply_this_year
deductions:      # pension: total_contributions + override_deductible
                 # mortgage_interest: interest_paid + loan_year
                 # life_insurance, dip, donations
children:        # list: first_name, last_name, birth_number,
                 # months_1st_child, months_2nd_child, months_3rd_child
bank_account:    # account_number, bank_code, bank_name
attachments:     # list: code (PP_POTPENZ etc.), filename, path (null = list only, no embed)
```

Test data: `data/test_2024.yaml` — anonymized 2024 return example.

---

## Real DPFDP7 XML structure (reverse-engineered from actual STORMWARE TAX output)

All elements are attribute-only (no child text). Order matters for EPO:

```
Pisemnost[@nazevSW, @verzeSW]
  DPFDP7[]
    VetaD    — declaration header + computed totals (kc_zbyvpred, kc_zalzavc,
               kc_dan_celk, m_deti/m_deti2/m_deti3, kc_op15_1a, kc_dazvyhod …)
    VetaP    — taxpayer identity (dic, rod_c, c_pracufo, name, address, email)
    VetaO    — income summary (kc_zakldan, kc_zakldan23, kc_zd6/7/8/10,
               celk_sl4=§34 applied, celk_sl5=§34 remaining, kc_uhrn, kc_ztrata2)
    VetaS    — §15 deductions (kc_op15_12, kc_odcelk, kc_zdsniz, kc_zdzaokr, da_dan16)
    VetaA    — one per child (vyzdite_r_cislo, jmeno, prijmeni, pocmes/pocmes2/pocmes3)
    VetaB    — attachment counts (priloha1, priloha2, potv_zam, pril_ztraty, …)
    VetaT    — §7 self-employment (c_nace, pr_sazba, vyd7proc, kc_prij7/vyd7/hosp_rozd)
    VetaV    — §10 totals (kc_prij10, kc_vyd10, kc_zd10p, uhrn_prijmy10/vydaje10/rozdil10)
    VetaJ    — one per §10 income type (druh_prij10, kod_dr_prij10=D|F,
               prijmy10, vydaje10, rozdil10)
    VetaW    — §38f summary (da_zazahr, uhrn_uzndan, uhrn_neuzndan)
    VetaL    — one per foreign country (kod_statu, kc_prijzap, da_zahr, da_uznzap,
               kc_k_zapzahr=ceiling, proczahr, roz_od12=unrecognized)
    VetaM    — §34 loss details (prilztr_sl1=year, sl2=original, sl3=prev_applied,
               sl4=applied_this_year, sl5=remaining)
    VetaN    — refund bank (kc_preplatek, zp_vrac="U", zvp_c_komds, zvp_k_bank, zvp_naz_bank)
    Vetab    — lowercase! one per employer (zamestnavatel, kc_prij6p, kc_zalzavcp)
    Vetad    — one per foreign income item for double-taxation list
    Prilohy/PredepsanaPriloha  — base64 attachments
```

**Critical gotcha:** `c_pop` in `VetaP` must be a pure integer (XSD enforces this).
Address "189/35" → `c_pop=189`, `c_orient=35`. The builder splits on `/` automatically.

---

## Bugs found and fixed (tested against 2024 actual filed return)

### Bug 1 — §7 rounding (off by 1 CZK)

`calculator.py compute_pr7_expenses` returned unrounded expenses.
Net was computed as `income − unrounded_expenses` instead of `income − floor(expenses)`.

**Fix:** added `.to_integral_value(rounding="ROUND_FLOOR")` before returning.

**Correct approach:** floor each component independently before subtracting.
189,857 × 0.60 = 113,914.2 → floor = 113,914 → net = 75,943 ✓

### Bug 2 — §10 cross-type netting (off by 3,193 CZK)

`engine.py` was computing `§10 ZD = max(sum_income − sum_expenses, 0)`.
DEGIRO's −39,031 securities loss wiped out Zonky's +3,193 "other" profit.

**Fix:** per-row `max(inc − exp, 0)` — each row independently floored at zero.
D-type (securities) losses do NOT offset F-type (other) income.
Citation: `§10 odst. 4 zákona č. 586/1992 Sb.`

### Bug 3 — `kc_zalzavc` wrong value (off by 545,694 CZK)

`kc_zalzavc` in `VetaD` means "zálohy zaplacené zaměstnavatelem" = total tax **withheld**
by all employers. Code was using `total_emp_credits` (= 30,840, the slevy) instead of
`total_tax_withheld` (= 417,233 + 159,301 = 576,534).

**Fix:** `kc_zalzavc = total_tax_withheld`.

### Bug 4 — §34 apply_this_year in test YAML hardcoded to stale value

Agent had initially set `apply_this_year: 78892` (before Bug 2 was fixed).
Correct value after all fixes: 75,943 + 2,950 + 3,193 = 82,086.

**Fix:** updated `data/test_2024.yaml` to `apply_this_year: 82086`.

---

## Known limitation — §38f foreign credit ceiling (22 CZK deviation)

**Generated:** foreign credit = 356 CZK (78 Twino + 278 Mintos, no ceiling applied to Mintos)  
**Actual filed:** 334 CZK (78 Twino + 256.04 Mintos — Mintos capped at ceiling)

Our ceiling formula: `(foreign_income / kc_zdzaokr) × da_dan16`

STORMWARE uses a slightly different denominator — likely `kc_zakldan23` (ZD before §34
reduction and §15 deductions = 3,420,373) or a different tax numerator. We have not fully
reverse-engineered this. Residual refund error: 24 CZK out of 8,853 CZK (0.27%).

**Workaround:** manually adjust `apply_this_year` or accept the 24 CZK difference.

---

## Accuracy vs actual amended 2024 return

| Field | Generated | Actual | |
|-------|-----------|--------|-|
| §6 ZD | 3,338,287 | 3,338,287 | ✓ |
| §7 ZD | 75,943 | 75,943 | ✓ |
| §8 ZD | 2,950 | 2,950 | ✓ |
| §10 ZD | 3,193 | 3,193 | ✓ |
| §34 applied | 82,086 | 82,086 | ✓ |
| Total ZD | 3,338,287 | 3,338,287 | ✓ |
| §15 deductions | 20,800 | 20,800 | ✓ |
| ZD rounded | 3,317,400 | 3,317,400 | ✓ |
| Gross tax | 636,377 | 636,377 | ✓ |
| §35ba credits | 30,840 | 30,840 | ✓ |
| §35c credits | 37,524 | 37,524 | ✓ |
| Foreign credit | 356 | 334 | ✗ +22 |
| Tax withheld | 576,534 | 576,534 | ✓ |
| Refund | −8,877 | −8,853 | ✗ −24 |

XSD validation: ✓ passes  
EPO test-mode: ✓ passes (same known warnings as actual STORMWARE filing)

---

## CLI reference

```bash
# Generate XML from YAML input
cztax generate dpfdp7 input.yaml --output return.xml

# Generate + Markdown audit trail
cztax generate dpfdp7 input.yaml --output return.xml --audit

# Print all field documentation (25 YAML paths with §§ citations)
cztax generate dpfdp7 --explain

# Deep-dive one field
cztax generate dpfdp7 --explain-field deductions.pension.override_deductible

# Amendment (oprDPFO) from original XML
cztax generate dpfdp7 input.yaml --output amended.xml --amendment original.xml
```

Exit codes: 0 = OK, 1 = input errors, 2 = post-generation XSD fail.

---

## Tax constants (2024) in `calculator.py`

```python
BRACKET_THRESHOLD = {"2024": Decimal("1582812"), "2025": Decimal("1676052")}
RATE_LOW  = Decimal("0.15")
RATE_HIGH = Decimal("0.23")
SL_POP    = {"2024": 30840}
SL_DITE   = {"2024": [0, 15204, 22320, 27840]}  # index = ordinal (1-based)
NZ_PENZ_BASE = {"2024": 12000, "2025": 20400}   # monthly threshold × 12
NZ_PENZ_CAP  = {"2024": 24000, "2025": 48000}   # 2025 cap includes DIP
NZ_UROK_CAP  = {"pre_2021": 300000, "2021_plus": 150000}
PR7_FLAT_CAP = {60: 1200000, 80: 1600000, 40: 800000, 30: 600000}
```

**2025 change:** pension + DIP combined cap 48,000 CZK; threshold 1,700 CZK/month.
Engine forks on `meta.tax_year` throughout.

---

## Warning catalogue (30 warnings)

Severities: ERROR (blocks generation), WARNING (prints, continues), INFO (informational).

Key warnings:
- **W-601** WARNING — multiple employer certificates
- **W-701** WARNING — §7 paušál cap exceeded (60% → max 1,200,000 CZK)
- **W-803** WARNING — foreign P2P: must declare gross + credit, not net
- **W-804** WARNING — Zonky §8 vs §10 classification ambiguity
- **W-1001** WARNING — crypto is §10, no time-test exemption
- **W-1501** ERROR — pension deduction cap exceeded
- **W-1503** ERROR — mortgage interest cap (loan year dependent)
- **W-1506** ERROR — §34 applied exceeds §7+§8+§9+§10 net
- **W-2001** ERROR — sl_pop must be exactly 30,840 for 2024
- **W-3001** INFO — 23% bracket triggered (threshold 1,582,812 CZK for 2024)
- **W-3002** WARNING — employer credits double-claiming detection
- **W-4001** WARNING — amendment kc_rozdil_dp explanation
- **W-4002** WARNING — amendment filed after 3-year limitation period

---

## Design decisions

1. **`decimal.Decimal` everywhere** — no floats. Czech law requires floor-rounding per
   component (`§146 zákon č. 280/2009 Sb.`). Float arithmetic causes 1 CZK errors.

2. **Per-row §10 floor** — each §10 item's diff is `max(income − expenses, 0)` before
   summing. Cross-type netting is not allowed under Czech law.

3. **`override_deductible` field for pension** — Allianz certificate states the deductible
   explicitly; trust the provider's number over engine recomputation. Always verify the
   certificate references the correct tax year (2024 threshold ≠ 2025 threshold).

4. **`kc_zalzavc` = tax withheld, not credits applied** — common confusion because both
   employer certificates and the YAML have a "credits_applied" field. The VetaD field
   `kc_zalzavc` is strictly zálohy = advance tax payments withheld, not slevy.

5. **Attachment embedding** — `path: null` in YAML = list the attachment in XML with an
   empty base64 body (passes XSD but EPO flags as empty file). Provide real file path to
   embed actual content.

---

## Related tools and skills

- `/validate-tax-return` — Claude Code skill to batch-validate all XMLs in a vysledek/ dir
- `cztax validate FILE` — XSD validation
- `cztax test-epo FILE` — EPO API test-mode
- `examples-cases-data/txtified/2024-2025/pozntaxing.md` — how the 2024 return was built
  (includes ambiguities, NACE 649920 EPO issue, §38f ceiling discrepancy)
