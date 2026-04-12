"""Warning catalogue for the DPFDP7 generator.

Each ``TaxWarning`` has a stable ID, a severity level, a bilingual message, and
a statutory citation.  The ``check_*`` functions accept the parsed input model
and return a (possibly empty) list of ``TaxWarning`` objects.

Severities
----------
ERROR   – must be fixed before XML can be generated
WARNING – legal or procedural issue that requires attention
INFO    – informational notice; no action required
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Optional

from czech_tax.generator.schema import TaxReturnInput
from czech_tax.generator.calculator import (
    PR7_FLAT_CAP,
    NZ_PENZ_CAP,
    NZ_UROK_CAP,
    BRACKET_THRESHOLD,
    SL_POP,
    compute_pr7_expenses,
)


class Severity(str, Enum):
    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"


@dataclass
class TaxWarning:
    """A single advisory / error produced during validation."""

    id: str
    severity: Severity
    message_en: str
    message_cz: str
    citation: str
    context: dict = field(default_factory=dict)

    def __str__(self) -> str:
        return f"[{self.severity.value}] {self.id}: {self.message_en}"


# ---------------------------------------------------------------------------
# Individual check functions
# ---------------------------------------------------------------------------

def check_employment(data: TaxReturnInput) -> list[TaxWarning]:
    """Checks related to §6 employment income."""
    warnings: list[TaxWarning] = []
    employers = data.employment

    if len(employers) > 1:
        warnings.append(TaxWarning(
            id="W-601",
            severity=Severity.WARNING,
            message_en=(
                "Multiple employer certificates detected. "
                "Verify that ALL potvrzení are included and that incomes match."
            ),
            message_cz=(
                "Detekováno více potvrzení od zaměstnavatelů. "
                "Zkontrolujte, zda jsou zahrnuta VŠECHNA potvrzení a příjmy souhlasí."
            ),
            citation="§38l zákona č. 586/1992 Sb.",
        ))

    for emp in employers:
        if emp.tax_withheld == 0 and emp.income > 0:
            warnings.append(TaxWarning(
                id="W-602",
                severity=Severity.WARNING,
                message_en=(
                    f"Employer '{emp.employer}' has income {emp.income} CZK but "
                    "tax_withheld=0. Possible DPP/DPČ with withholding-exempt regime."
                ),
                message_cz=(
                    f"Zaměstnavatel '{emp.employer}' vykazuje příjem {emp.income} Kč, "
                    "ale srážka daně je 0. Možná DPP/DPČ ze zvláštní sazby daně."
                ),
                citation="§6 odst. 4 zákona č. 586/1992 Sb.",
            ))

        # Super-gross sanity: employer pays ~33.8% on top; ratio of withheld/income
        # should be roughly 15–23%.  Less than 12% is suspicious (might signal
        # the certificate is the net-of-insurance figure, not gross).
        if emp.income > 0:
            ratio = emp.tax_withheld / emp.income
            if ratio < 0.12:
                warnings.append(TaxWarning(
                    id="W-603",
                    severity=Severity.INFO,
                    message_en=(
                        f"Employer '{emp.employer}': tax/income ratio "
                        f"{ratio:.1%} < 12 %. Verify the income figure is gross "
                        "(before employer social/health contributions are added)."
                    ),
                    message_cz=(
                        f"Zaměstnavatel '{emp.employer}': poměr daně/příjmu "
                        f"{ratio:.1%} < 12 %. Zkontrolujte, zda je příjem uváděn "
                        "hrubý (před sociálním a zdravotním pojistným zaměstnavatele)."
                    ),
                    citation="§6 odst. 13 zákona č. 586/1992 Sb.",
                    context={"employer": emp.employer, "ratio": f"{ratio:.4f}"},
                ))

    return warnings


def check_self_employment(data: TaxReturnInput) -> list[TaxWarning]:
    """Checks related to §7 self-employment income."""
    warnings: list[TaxWarning] = []
    se = data.self_employment
    if not se.active:
        return warnings

    year_str = str(data.meta.tax_year)
    income = Decimal(se.income_czk)

    if se.expense_method == "flat" and se.flat_rate_pct is not None:
        cap = PR7_FLAT_CAP.get(se.flat_rate_pct, 0)
        computed = income * Decimal(se.flat_rate_pct) / Decimal(100)
        if computed > Decimal(cap):
            warnings.append(TaxWarning(
                id="W-701",
                severity=Severity.WARNING,
                message_en=(
                    f"Flat-rate paušál ({se.flat_rate_pct}%) would give "
                    f"{int(computed):,} CZK but is capped at {cap:,} CZK."
                ),
                message_cz=(
                    f"Paušální výdaje ({se.flat_rate_pct}%) by činily "
                    f"{int(computed):,} Kč, ale jsou omezeny na {cap:,} Kč."
                ),
                citation="§7 odst. 7 písm. b) zákona č. 586/1992 Sb.",
            ))

    if se.expense_method == "flat" and len(data.children) > 0:
        warnings.append(TaxWarning(
            id="W-702",
            severity=Severity.INFO,
            message_en=(
                "Flat-rate paušál (§7) and child credit (§35c) interaction: "
                "§35ca limits joint application when spouse credit (§35ba b) "
                "is also claimed."
            ),
            message_cz=(
                "Kombinace paušálních výdajů (§7) a daňového zvýhodnění na dítě "
                "(§35c): §35ca omezuje souběh s uplatněním slevy na manžela/ku (§35ba b)."
            ),
            citation="§35ca zákona č. 586/1992 Sb.",
        ))

    if income > Decimal(2_000_000):
        warnings.append(TaxWarning(
            id="W-703",
            severity=Severity.WARNING,
            message_en=(
                f"§7 income {int(income):,} CZK exceeds 2 000 000 CZK. "
                "Check VAT registration obligation."
            ),
            message_cz=(
                f"Příjmy ze §7 ve výši {int(income):,} Kč překračují 2 000 000 Kč. "
                "Zkontrolujte povinnost registrace k DPH."
            ),
            citation="§6 zákon č. 235/2004 Sb. (o DPH)",
        ))

    # Net §7 loss
    expenses = compute_pr7_expenses(
        income,
        se.expense_method,
        se.flat_rate_pct,
        Decimal(se.actual_expenses_czk or 0),
        data.meta.tax_year,
    )
    if income - expenses < Decimal(0):
        warnings.append(TaxWarning(
            id="W-704",
            severity=Severity.INFO,
            message_en=(
                "§7 shows a loss. The loss can only be carried forward; "
                "it cannot be applied against §6 (employment) income."
            ),
            message_cz=(
                "§7 vykazuje ztrátu. Ztrátu lze jen převádět do dalších let; "
                "nelze ji uplatnit vůči příjmům ze §6 (zaměstnání)."
            ),
            citation="§34 odst. 1 zákona č. 586/1992 Sb.",
        ))

    warnings.append(TaxWarning(
        id="W-705",
        severity=Severity.INFO,
        message_en=(
            "Remember: OSVČ must separately file and pay social/health insurance "
            "advances (§15 zákon č. 589/1992 Sb.)."
        ),
        message_cz=(
            "Nezapomeňte: OSVČ musí samostatně podat přehledy a hradit zálohy "
            "na sociální a zdravotní pojistné (§15 zákon č. 589/1992 Sb.)."
        ),
        citation="§15 zákon č. 589/1992 Sb.",
    ))

    return warnings


def check_capital_income(data: TaxReturnInput) -> list[TaxWarning]:
    """Checks related to §8 capital income."""
    warnings: list[TaxWarning] = []
    ci = data.capital_income
    if not ci.active:
        return warnings

    for item in ci.items:
        if item.type == "securities_sale":
            warnings.append(TaxWarning(
                id="W-801",
                severity=Severity.WARNING,
                message_en=(
                    f"Securities sale '{item.source}': ensure holding period is "
                    "documented. Sales within 3 years are not exempt under §4(1)(w)."
                ),
                message_cz=(
                    f"Prodej cenných papírů '{item.source}': doložte dobu držení. "
                    "Prodeje do 3 let nejsou osvobozeny dle §4 odst. 1 písm. w)."
                ),
                citation="§4 odst. 1 písm. w) zákona č. 586/1992 Sb.",
            ))

        if item.country_code and item.foreign_tax_czk > 0:
            warnings.append(TaxWarning(
                id="W-802",
                severity=Severity.INFO,
                message_en=(
                    f"Foreign income '{item.source}' ({item.country_code}): "
                    "annual ČNB rate used by default. You may use per-transaction "
                    "rates instead (§38)."
                ),
                message_cz=(
                    f"Zahraniční příjem '{item.source}' ({item.country_code}): "
                    "výchozí kurz je roční průměr ČNB. Možno použít kurz ke dni "
                    "transakce (§38)."
                ),
                citation="§38 zákona č. 586/1992 Sb.",
            ))

        if item.country_code and item.type in ("p2p_interest", "foreign_interest"):
            warnings.append(TaxWarning(
                id="W-803",
                severity=Severity.WARNING,
                message_en=(
                    f"Foreign P2P/interest '{item.source}': you must declare GROSS "
                    "income and separately claim foreign tax credit under §38f. "
                    "Do NOT subtract foreign tax from income."
                ),
                message_cz=(
                    f"Zahraniční P2P úrok '{item.source}': uvádějte HRUBÝ příjem "
                    "a zahraniční daň uplatněte jako zápočet dle §38f. "
                    "NESNIŘUJTE příjem o zahraniční daň."
                ),
                citation="§38f zákona č. 586/1992 Sb.",
            ))

    # Check for Zonky in §8 – classification ambiguity
    sources = [i.source.lower() for i in ci.items]
    if any("zonky" in s for s in sources):
        warnings.append(TaxWarning(
            id="W-804",
            severity=Severity.WARNING,
            message_en=(
                "Zonky income classification: interest from P2P lending may be §8 "
                "(capital income) or §10 (other income) depending on the instrument. "
                "Confirm with your potvrzení."
            ),
            message_cz=(
                "Příjmy ze Zonky: úroky z P2P půjček mohou být §8 (kapitálové příjmy) "
                "nebo §10 (ostatní příjmy) podle povahy instrumentu. "
                "Ověřte s potvrzením o příjmech."
            ),
            citation="§8 odst. 1 písm. g) zákona č. 586/1992 Sb.",
        ))

    # Check §8 net not going negative
    total_income = sum(i.income_czk for i in ci.items)
    total_expenses = sum(i.expenses_czk for i in ci.items)
    if total_income - total_expenses < 0:
        warnings.append(TaxWarning(
            id="W-805",
            severity=Severity.WARNING,
            message_en=(
                "Net §8 income is negative. The §8 tax base is floored at 0; "
                "the excess loss cannot be carried forward (§8 odst. 7)."
            ),
            message_cz=(
                "Čistý příjem dle §8 je záporný. Dílčí základ daně dle §8 je min. 0; "
                "přebývající ztrátu nelze převádět do dalších let (§8 odst. 7)."
            ),
            citation="§8 odst. 7 zákona č. 586/1992 Sb.",
        ))

    # Foreign dividend credit ceiling check (simplified; full check in engine)
    for item in ci.items:
        if item.foreign_tax_czk > 0 and item.income_czk > 0:
            implied_rate = item.foreign_tax_czk / item.income_czk
            if implied_rate > 0.25:
                warnings.append(TaxWarning(
                    id="W-806",
                    severity=Severity.WARNING,
                    message_en=(
                        f"Foreign tax on '{item.source}' implies "
                        f"{implied_rate:.0%} effective rate — foreign credit "
                        "ceiling (§38f odst. 2) will likely cap the credit."
                    ),
                    message_cz=(
                        f"Zahraniční daň u '{item.source}' implikuje sazbu "
                        f"{implied_rate:.0%} — strop zápočtu (§38f odst. 2) "
                        "pravděpodobně omezí uplatnitelnou částku."
                    ),
                    citation="§38f odst. 2 zákona č. 586/1992 Sb.",
                ))

    return warnings


def check_other_income(data: TaxReturnInput) -> list[TaxWarning]:
    """Checks related to §10 other income."""
    warnings: list[TaxWarning] = []
    oi = data.other_income
    if not oi.active:
        return warnings

    for item in oi.items:
        label_lower = item.label.lower()
        source_lower = item.source.lower()

        if "crypto" in label_lower or "krypto" in label_lower or "bitcoin" in source_lower:
            warnings.append(TaxWarning(
                id="W-1001",
                severity=Severity.WARNING,
                message_en=(
                    f"Crypto income '{item.source}': crypto assets are §10; "
                    "the 3-year holding-period exemption does NOT apply (§10 odst. 1 písm. b)."
                ),
                message_cz=(
                    f"Kryptoměnový příjem '{item.source}': kryptoměny jsou §10; "
                    "časový test 3 let SE NEVZTAHUJE (§10 odst. 1 písm. b)."
                ),
                citation="§10 odst. 1 písm. b) zákona č. 586/1992 Sb.",
            ))

        if item.type_code == "D" and item.expenses_czk == 0 and item.income_czk > 0:
            warnings.append(TaxWarning(
                id="W-1002",
                severity=Severity.WARNING,
                message_en=(
                    f"Securities/crypto '{item.source}': expenses_czk=0. "
                    "If cost basis is missing, the full proceeds will be taxed."
                ),
                message_cz=(
                    f"Cenné papíry/krypto '{item.source}': výdaje=0. "
                    "Bez doložení pořizovací ceny budou celé příjmy zdaněny."
                ),
                citation="§10 odst. 5 zákona č. 586/1992 Sb.",
            ))

    return warnings


def check_deductions(data: TaxReturnInput) -> list[TaxWarning]:
    """Checks related to §15 deductions."""
    warnings: list[TaxWarning] = []
    ded = data.deductions
    tax_year = data.meta.tax_year
    key = str(tax_year) if str(tax_year) in NZ_PENZ_CAP else "2024"

    # Pension
    if ded.pension.active:
        cap = NZ_PENZ_CAP.get(key, 24000)
        threshold_monthly = 1000 if tax_year <= 2024 else 1700
        threshold_annual = threshold_monthly * 12

        if ded.pension.override_deductible and ded.pension.override_deductible > cap:
            warnings.append(TaxWarning(
                id="W-1501",
                severity=Severity.ERROR,
                message_en=(
                    f"Pension deductible override {ded.pension.override_deductible:,} CZK "
                    f"exceeds annual cap {cap:,} CZK for {tax_year}."
                ),
                message_cz=(
                    f"Zadaná výše penzijního odpočtu {ded.pension.override_deductible:,} Kč "
                    f"překračuje roční strop {cap:,} Kč pro rok {tax_year}."
                ),
                citation="§15 odst. 5 zákona č. 586/1992 Sb.",
            ))

        threshold_note = "1 000 Kč/měs." if tax_year <= 2024 else "1 700 Kč/měs."
        warnings.append(TaxWarning(
            id="W-1502",
            severity=Severity.INFO,
            message_en=(
                f"Pension deduction threshold for {tax_year}: "
                f"{threshold_monthly} CZK/month ({threshold_annual} CZK/year). "
                "Only contributions above that threshold are deductible."
            ),
            message_cz=(
                f"Práh pro odpočet penzijního spoření v roce {tax_year}: "
                f"{threshold_note} ({threshold_annual} Kč/rok). "
                "Odečíst lze jen příspěvky nad tento práh."
            ),
            citation="§15a odst. 5 zákona č. 586/1992 Sb.",
        ))

    # Mortgage
    if ded.mortgage_interest.active and ded.mortgage_interest.interest_paid > 0:
        loan_year = ded.mortgage_interest.loan_year
        cap = NZ_UROK_CAP["2021_plus"] if (loan_year and loan_year >= 2021) else NZ_UROK_CAP["pre_2021"]
        cap_label = "150 000" if (loan_year and loan_year >= 2021) else "300 000"
        warnings.append(TaxWarning(
            id="W-1503",
            severity=Severity.INFO,
            message_en=(
                f"Mortgage interest cap: {cap_label} CZK "
                f"({'2021+ loan' if loan_year and loan_year >= 2021 else 'pre-2021 loan'})."
            ),
            message_cz=(
                f"Strop odpočtu úroků: {cap_label} Kč "
                f"({'úvěr od 2021' if loan_year and loan_year >= 2021 else 'úvěr před 2021'})."
            ),
            citation="§15 odst. 3 zákona č. 586/1992 Sb.",
        ))

    return warnings


def check_loss_carryover(
    data: TaxReturnInput,
    non_sec6_net: Decimal,
) -> list[TaxWarning]:
    """Check §34 loss application."""
    warnings: list[TaxWarning] = []
    lc = data.loss_carryover
    if not lc.active or lc.apply_this_year == 0:
        return warnings

    if Decimal(lc.apply_this_year) > non_sec6_net:
        warnings.append(TaxWarning(
            id="W-1506",
            severity=Severity.ERROR,
            message_en=(
                f"Loss carryover applied ({lc.apply_this_year:,} CZK) exceeds "
                f"eligible §7+§8+§9+§10 net income ({int(non_sec6_net):,} CZK). "
                "Loss can only be applied against non-§6 income."
            ),
            message_cz=(
                f"Uplatňovaná ztráta ({lc.apply_this_year:,} Kč) překračuje "
                f"způsobilý základ §7+§8+§9+§10 ({int(non_sec6_net):,} Kč). "
                "Ztrátu lze uplatnit pouze vůči ne-§6 příjmům."
            ),
            citation="§34 odst. 1 zákona č. 586/1992 Sb.",
        ))

    return warnings


def check_credits(
    data: TaxReturnInput,
    total_credits: Decimal,
    gross_tax: Decimal,
) -> list[TaxWarning]:
    """Check §35ba / §35c credit interactions."""
    warnings: list[TaxWarning] = []
    tax_year = data.meta.tax_year
    key = str(tax_year) if str(tax_year) in SL_POP else "2024"
    sl_pop = SL_POP.get(key, 30840)

    # Check sl_pop value (should be exactly 30 840 for 2024/2025)
    if sl_pop != 30840:
        warnings.append(TaxWarning(
            id="W-2001",
            severity=Severity.WARNING,
            message_en=f"Basic taxpayer credit for {tax_year} should be 30 840 CZK.",
            message_cz=f"Základní sleva na poplatníka pro rok {tax_year} má být 30 840 Kč.",
            citation="§35ba odst. 1 písm. a) zákona č. 586/1992 Sb.",
        ))

    # Credits exceed tax → daňový bonus
    if total_credits > gross_tax:
        bonus = total_credits - gross_tax
        warnings.append(TaxWarning(
            id="W-2004",
            severity=Severity.INFO,
            message_en=(
                f"Credits ({int(total_credits):,} CZK) exceed gross tax "
                f"({int(gross_tax):,} CZK). Daňový bonus = {int(bonus):,} CZK "
                "will be refunded."
            ),
            message_cz=(
                f"Slevy ({int(total_credits):,} Kč) převyšují daň "
                f"({int(gross_tax):,} Kč). Daňový bonus = {int(bonus):,} Kč "
                "bude vyplacen."
            ),
            citation="§35c odst. 3 zákona č. 586/1992 Sb.",
        ))

    # Duplicate credits from employers
    total_employer_credits = sum(e.credits_applied for e in data.employment)
    if total_employer_credits > 0:
        warnings.append(TaxWarning(
            id="W-3002",
            severity=Severity.WARNING,
            message_en=(
                f"Employers applied {total_employer_credits:,} CZK of credits. "
                "Ensure these are NOT double-counted in this return."
            ),
            message_cz=(
                f"Zaměstnavatelé uplatnili slevy ve výši {total_employer_credits:,} Kč. "
                "Ujistěte se, že v přiznání NEDOCHÁZÍ k duplicitnímu uplatnění."
            ),
            citation="§38k odst. 5 zákona č. 586/1992 Sb.",
        ))

    return warnings


def check_bracket(
    data: TaxReturnInput,
    zd_rounded: Decimal,
) -> list[TaxWarning]:
    """Warn if the 23% bracket is triggered."""
    warnings: list[TaxWarning] = []
    tax_year = data.meta.tax_year
    key = str(tax_year) if str(tax_year) in BRACKET_THRESHOLD else "2024"
    threshold = BRACKET_THRESHOLD[key]

    if zd_rounded > threshold:
        excess = zd_rounded - threshold
        warnings.append(TaxWarning(
            id="W-3001",
            severity=Severity.INFO,
            message_en=(
                f"23% tax bracket triggered. Threshold: {int(threshold):,} CZK; "
                f"excess: {int(excess):,} CZK."
            ),
            message_cz=(
                f"Uplatní se sazba 23%. Práh: {int(threshold):,} Kč; "
                f"přesah: {int(excess):,} Kč."
            ),
            citation="§16 odst. 1 zákona č. 586/1992 Sb.",
        ))

    return warnings


def check_amendment(data: TaxReturnInput) -> list[TaxWarning]:
    """Checks specific to additional/amendment returns (dodatečné DAP)."""
    warnings: list[TaxWarning] = []
    if data.meta.form_type == "D":
        warnings.append(TaxWarning(
            id="W-4001",
            severity=Severity.INFO,
            message_en=(
                "Amendment return (dodatečné DAP): the XML field kc_rozdil_dp "
                "must contain the difference from the original filing."
            ),
            message_cz=(
                "Dodatečné DAP: pole kc_rozdil_dp musí obsahovat rozdíl vůči "
                "původnímu podání."
            ),
            citation="§141 zákon č. 280/2009 Sb. (daňový řád)",
        ))

        if data.meta.tax_year < 2022:  # current year 2025 - 3
            warnings.append(TaxWarning(
                id="W-4002",
                severity=Severity.WARNING,
                message_en=(
                    f"Amendment for {data.meta.tax_year}: verify the 3-year statute "
                    "of limitations has not expired (§148 odst. 1 DŘ)."
                ),
                message_cz=(
                    f"Dodatečné DAP za rok {data.meta.tax_year}: ověřte, zda "
                    "neuplynula 3letá lhůta pro doměření (§148 odst. 1 DŘ)."
                ),
                citation="§148 odst. 1 zákon č. 280/2009 Sb.",
            ))

    return warnings


# ---------------------------------------------------------------------------
# Run all checks
# ---------------------------------------------------------------------------

def run_all_checks(
    data: TaxReturnInput,
    non_sec6_net: Decimal,
    total_credits: Decimal,
    gross_tax: Decimal,
    zd_rounded: Decimal,
) -> list[TaxWarning]:
    """Run every registered check and return the combined list.

    Args:
        data:          Validated YAML input.
        non_sec6_net:  Sum of §7+§8+§9+§10 net dílčí základy (may be negative).
        total_credits: Sum of all §35ba + §35c credits.
        gross_tax:     Tax before credits (from compute_tax).
        zd_rounded:    Rounded základ daně.

    Returns:
        Flat list of all TaxWarning objects.
    """
    all_warnings: list[TaxWarning] = []
    all_warnings.extend(check_employment(data))
    all_warnings.extend(check_self_employment(data))
    all_warnings.extend(check_capital_income(data))
    all_warnings.extend(check_other_income(data))
    all_warnings.extend(check_deductions(data))
    all_warnings.extend(check_loss_carryover(data, non_sec6_net))
    all_warnings.extend(check_credits(data, total_credits, gross_tax))
    all_warnings.extend(check_bracket(data, zd_rounded))
    all_warnings.extend(check_amendment(data))
    return all_warnings
