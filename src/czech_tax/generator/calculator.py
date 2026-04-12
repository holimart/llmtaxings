"""Tax arithmetic for Czech personal income tax (DPFDP7).

All monetary values use ``decimal.Decimal`` to avoid floating-point errors.
Integer rounding follows Czech tax law § 146 zákona č. 280/2009 Sb. (daňový řád):
amounts are floored (truncated toward zero) to whole CZK before being placed in
the XML.

Key thresholds (2024):
    * 15 % rate  → up to 1 582 812 CZK of základ daně (36× průměrná mzda)
    * 23 % rate  → anything above that threshold
    * Basic taxpayer credit (sl_pop)   → 30 840 CZK
    * Child credit 1st child            → 15 204 CZK / year
    * Child credit 2nd child            → 22 320 CZK / year
    * Child credit 3rd+ child           → 27 840 CZK / year
    * Pension deduction base threshold  → 1 000 CZK/month (2024)
    * Pension deduction cap             → 24 000 CZK (2024)
    * Mortgage interest cap (2021+)     → 150 000 CZK
    * Mortgage interest cap (pre-2021)  → 300 000 CZK
"""

from __future__ import annotations

from decimal import ROUND_DOWN, Decimal

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BRACKET_THRESHOLD: dict[str, Decimal] = {
    "2024": Decimal("1582812"),
    "2025": Decimal("1676052"),
}

RATE_LOW = Decimal("0.15")
RATE_HIGH = Decimal("0.23")

SL_POP: dict[str, int] = {
    "2024": 30840,
    "2025": 30840,
}

# Index 0 unused; index 1 = 1st child, 2 = 2nd child, 3 = 3rd+
SL_DITE: dict[str, list[int]] = {
    "2024": [0, 15204, 22320, 27840],
    "2025": [0, 15204, 22320, 27840],
}

# Monthly contribution above which pension is deductible (§15a odst. 5)
NZ_PENZ_MONTHLY_THRESHOLD: dict[str, int] = {
    "2024": 1000,
    "2025": 1700,
}

# Maximum total pension deduction per year
NZ_PENZ_CAP: dict[str, int] = {
    "2024": 24000,
    "2025": 48000,
}

NZ_UROK_CAP: dict[str, int] = {
    "pre_2021": 300000,
    "2021_plus": 150000,
}

# Maximum deductible expenses per flat-rate % (paušál) – §7 odst. 7
PR7_FLAT_CAP: dict[int, int] = {
    80: 1600000,
    60: 1200000,
    40: 800000,
    30: 600000,
}


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _int_floor(value: Decimal) -> int:
    """Floor a Decimal to int (toward zero) per Czech tax rounding rules.

    Czech law (§ 146 DŘ) requires that partial-CZK amounts in the tax return
    are floored (not rounded) to whole CZK.
    """
    return int(value.to_integral_value(rounding=ROUND_DOWN))


def _year_key(tax_year: int) -> str:
    """Return the string key for year-keyed dicts, defaulting to '2024'."""
    key = str(tax_year)
    return key if key in BRACKET_THRESHOLD else "2024"


# ---------------------------------------------------------------------------
# §7 self-employment expenses
# ---------------------------------------------------------------------------

def compute_pr7_expenses(
    income: Decimal,
    method: str,
    flat_rate_pct: int | None,
    actual: Decimal | None,
    tax_year: int,
) -> Decimal:
    """Compute §7 allowable expenses for self-employment income.

    For the 'flat' method, expenses = income × (flat_rate_pct / 100), capped at
    PR7_FLAT_CAP[flat_rate_pct].  For the 'actual' method the raw actual figure
    is returned unchanged.

    Args:
        income:        Gross §7 income in CZK as Decimal.
        method:        'flat' or 'actual'.
        flat_rate_pct: Paušál percentage (80, 60, 40, or 30); used when method='flat'.
        actual:        Actual expenses in CZK; used when method='actual'.
        tax_year:      Filing year (int), used for future threshold changes.

    Returns:
        Allowable expenses as Decimal (not floored; caller floors if needed).
    """
    if method == "actual":
        return actual if actual is not None else Decimal(0)

    if flat_rate_pct is None:
        flat_rate_pct = 60
    rate = Decimal(flat_rate_pct) / Decimal(100)
    raw = income * rate
    cap = Decimal(PR7_FLAT_CAP.get(flat_rate_pct, 1200000))
    # Floor expenses to whole CZK before returning so that the net (income − expenses)
    # is computed as  income − floor(expenses), not floor(income × rate).  This matches
    # the STORMWARE TAX behaviour: floor each component independently.
    return min(raw.to_integral_value(rounding="ROUND_FLOOR"), cap)


# ---------------------------------------------------------------------------
# §15 pension deduction
# ---------------------------------------------------------------------------

def compute_nz_penz(
    total_contributions: int,
    tax_year: int,
    override: int | None = None,
) -> Decimal:
    """Compute the deductible pension contribution amount (§15 odst. 5).

    The deductible amount is contributions in excess of the monthly threshold
    (1 000 CZK/month for 2024 → 12 000 CZK/year).  Capped at NZ_PENZ_CAP.

    If the provider supplies a certified deductible figure (override), that
    value is used directly (still subject to the annual cap).

    Args:
        total_contributions: Total contributions paid during the year in CZK.
        tax_year:            Filing year.
        override:            Provider-certified deductible amount (optional).

    Returns:
        Deductible amount as Decimal.
    """
    key = _year_key(tax_year)
    annual_threshold = NZ_PENZ_MONTHLY_THRESHOLD.get(key, 1000) * 12
    cap = Decimal(NZ_PENZ_CAP.get(key, 24000))

    if override is not None:
        return min(Decimal(override), cap)

    deductible = max(Decimal(total_contributions) - Decimal(annual_threshold), Decimal(0))
    return min(deductible, cap)


# ---------------------------------------------------------------------------
# §15 mortgage interest deduction
# ---------------------------------------------------------------------------

def compute_nz_urok(
    interest_paid: int,
    loan_year: int | None,
    tax_year: int,
) -> Decimal:
    """Compute the deductible mortgage interest amount (§15 odst. 3).

    Cap is 300 000 CZK for mortgages originated before 2021, 150 000 CZK for
    mortgages originated 2021 or later.

    Args:
        interest_paid: Interest paid during the year in CZK.
        loan_year:     Year the mortgage was originated.  None treated as pre-2021.
        tax_year:      Filing year (unused currently; placeholder for future changes).

    Returns:
        Deductible amount as Decimal.
    """
    if loan_year is not None and loan_year >= 2021:
        cap = Decimal(NZ_UROK_CAP["2021_plus"])
    else:
        cap = Decimal(NZ_UROK_CAP["pre_2021"])
    return min(Decimal(interest_paid), cap)


# ---------------------------------------------------------------------------
# Tax calculation (§16)
# ---------------------------------------------------------------------------

def compute_tax(zd: Decimal, tax_year: int) -> Decimal:
    """Compute gross income tax from the (rounded) základ daně.

    Applies the two-bracket structure of §16 zákona č. 586/1992 Sb.:
        * 15 % on the portion up to 36× průměrná mzda (BRACKET_THRESHOLD)
        * 23 % on anything above that threshold

    Args:
        zd:       Základ daně zaokrouhlený (rounded-down základ daně) in CZK.
        tax_year: Filing year (determines threshold amount).

    Returns:
        Gross tax as Decimal (may have cents; caller floors to int for XML).
    """
    key = _year_key(tax_year)
    threshold = BRACKET_THRESHOLD[key]

    if zd <= threshold:
        return zd * RATE_LOW
    else:
        tax_low = threshold * RATE_LOW
        tax_high = (zd - threshold) * RATE_HIGH
        return tax_low + tax_high


# ---------------------------------------------------------------------------
# §35c child credit
# ---------------------------------------------------------------------------

def compute_child_credit(
    months_1: int,
    months_2: int,
    months_3: int,
    tax_year: int,
) -> Decimal:
    """Compute the annual child tax credit (daňové zvýhodnění §35c).

    Each qualifying month earns 1/12 of the annual credit amount.

    Args:
        months_1:  Months the child qualifies as 1st child.
        months_2:  Months the child qualifies as 2nd child.
        months_3:  Months the child qualifies as 3rd+ child.
        tax_year:  Filing year (determines credit amounts).

    Returns:
        Child credit as Decimal.
    """
    key = _year_key(tax_year)
    rates = SL_DITE.get(key, SL_DITE["2024"])
    annual_1 = Decimal(rates[1])
    annual_2 = Decimal(rates[2])
    annual_3 = Decimal(rates[3])

    credit = (
        annual_1 * Decimal(months_1) / Decimal(12)
        + annual_2 * Decimal(months_2) / Decimal(12)
        + annual_3 * Decimal(months_3) / Decimal(12)
    )
    return credit


# ---------------------------------------------------------------------------
# §38f foreign tax credit ceiling
# ---------------------------------------------------------------------------

def compute_foreign_credit_ceiling(
    foreign_income_czk: Decimal,
    foreign_tax_czk: Decimal,
    total_zd: Decimal,
    total_dan: Decimal,
    tax_year: int,
) -> Decimal:
    """Compute the maximum creditable foreign tax under §38f odst. 2.

    The credit cannot exceed the Czech tax attributable to the foreign income:
        ceiling = (foreign_income / total_zd) × total_dan

    Args:
        foreign_income_czk: Foreign income (gross) in CZK.
        foreign_tax_czk:    Foreign withholding tax paid in CZK.
        total_zd:           Total základ daně in CZK.
        total_dan:          Czech gross tax before credits in CZK.
        tax_year:           Filing year (unused; placeholder).

    Returns:
        Maximum creditable amount as Decimal.
    """
    if total_zd == Decimal(0):
        return Decimal(0)
    ceiling = (foreign_income_czk / total_zd) * total_dan
    return min(foreign_tax_czk, ceiling)


# ---------------------------------------------------------------------------
# §6 employment aggregation
# ---------------------------------------------------------------------------

def aggregate_employment(
    employers: list[dict],
) -> tuple[int, int, int]:
    """Sum income, tax_withheld, and credits_applied across all employer records.

    Args:
        employers: List of dicts with keys 'income', 'tax_withheld', 'credits_applied'.

    Returns:
        Tuple of (total_income, total_tax_withheld, total_credits_applied) as int.
    """
    total_income = sum(e.get("income", 0) for e in employers)
    total_tax = sum(e.get("tax_withheld", 0) for e in employers)
    total_credits = sum(e.get("credits_applied", 0) for e in employers)
    return total_income, total_tax, total_credits


# ---------------------------------------------------------------------------
# Základ daně helpers
# ---------------------------------------------------------------------------

def compute_zd(gross_income: Decimal, deductions_total: Decimal) -> Decimal:
    """Compute základ daně (tax base) = gross_income − deductions, floored to 0.

    The result is an integer Decimal (no fractional CZK) per §146 DŘ.

    Args:
        gross_income:     Sum of all dílčí základy daně in CZK.
        deductions_total: Total §15 / §34 deductions in CZK.

    Returns:
        Non-negative Decimal základ daně, floored to integer CZK.
    """
    raw = gross_income - deductions_total
    if raw < Decimal(0):
        raw = Decimal(0)
    return Decimal(_int_floor(raw))


def compute_loss_34(apply_this_year: int, max_applicable: Decimal) -> Decimal:
    """Compute the §34 loss deduction actually applied this year.

    The requested amount is capped at max_applicable (sum of §7+§8+§9+§10 net
    income; loss cannot be applied against §6 income).

    Args:
        apply_this_year: Requested deduction amount from YAML.
        max_applicable:  Maximum permitted by law (non-§6 net income).

    Returns:
        Actual applied Decimal deduction.
    """
    requested = Decimal(apply_this_year)
    return min(requested, max(max_applicable, Decimal(0)))
