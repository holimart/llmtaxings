"""Orchestrator for the DPFDP7 XML generator pipeline.

Pipeline
--------
1. Load YAML → parse with ``TaxReturnInput`` (Pydantic v2)
2. Run all warning checks (collect)
3. Print warnings to the terminal (errors=red, warnings=yellow, info=cyan)
4. Abort if any ERROR-level warning
5. Calculate derived values (Decimal throughout)
6. Populate ``TaxData``
7. Build XML with ``xml_builder.build_xml``
8. XSD self-check with ``TaxValidator``
9. Write XML to output_path
10. Optionally write an audit Markdown report

Returns integer exit code: 0 = success, 1 = errors/validation failure.
"""

from __future__ import annotations

import sys
from decimal import ROUND_DOWN, Decimal
from pathlib import Path
from typing import Optional

import yaml
from rich.console import Console
from rich.table import Table

from czech_tax.generator.schema import TaxReturnInput
from czech_tax.generator.calculator import (
    SL_POP,
    aggregate_employment,
    compute_child_credit,
    compute_foreign_credit_ceiling,
    compute_loss_34,
    compute_nz_penz,
    compute_nz_urok,
    compute_pr7_expenses,
    compute_tax,
    compute_zd,
    _int_floor,
    _year_key,
)
from czech_tax.generator.warnings import Severity, TaxWarning, run_all_checks
from czech_tax.generator.xml_builder import (
    AttachmentData,
    ChildData,
    EmployerData,
    LossRowData,
    OtherIncomeItemData,
    TaxData,
    build_xml,
    load_attachment_b64,
)
from czech_tax.validator import TaxValidator

console = Console()


def _floor(d: Decimal) -> int:
    """Floor a Decimal to int."""
    return _int_floor(d)


def _round_down_100(d: Decimal) -> int:
    """Round down to nearest 100 CZK (§16 ZDP – základ daně se zaokrouhluje)."""
    return int((d // Decimal(100)) * Decimal(100))


class GeneratorEngine:
    """Orchestrates the full YAML → XML generation pipeline for DPFDP7."""

    def run(
        self,
        yaml_path: Path,
        output_path: Path,
        audit: bool = False,
        audit_output: Optional[Path] = None,
        amendment_xml: Optional[Path] = None,
        skip_xsd: bool = False,
    ) -> int:
        """Run the generation pipeline.

        Args:
            yaml_path:     Path to the input YAML file.
            output_path:   Path where the generated XML will be written.
            audit:         If True, also write a Markdown audit report.
            audit_output:  Path for the audit report (defaults to output with .md).
            amendment_xml: Path to the original XML for amendment returns.
            skip_xsd:      Skip the XSD validation step.

        Returns:
            0 on success, 1 on failure.
        """
        # ------------------------------------------------------------------ #
        # 1. Load and validate YAML                                           #
        # ------------------------------------------------------------------ #
        console.print(f"\n[bold cyan]Loading[/bold cyan] {yaml_path}")
        try:
            raw = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        except Exception as exc:
            console.print(f"[red]YAML parse error:[/red] {exc}")
            return 1

        try:
            data = TaxReturnInput.model_validate(raw)
        except Exception as exc:
            console.print(f"[red]Schema validation error:[/red]\n{exc}")
            return 1

        tax_year = data.meta.tax_year
        year_key = _year_key(tax_year)

        # ------------------------------------------------------------------ #
        # 2. Core calculations                                                #
        # ------------------------------------------------------------------ #

        # §6 Employment
        emp_list = [
            {"income": e.income, "tax_withheld": e.tax_withheld, "credits_applied": e.credits_applied}
            for e in data.employment
        ]
        total_emp_income, total_tax_withheld, total_emp_credits = aggregate_employment(emp_list)

        # §6 dílčí ZD = gross income (no expense deduction for §6)
        kc_zd6 = Decimal(total_emp_income)

        # §7 Self-employment
        se = data.self_employment
        kc_prij7 = Decimal(se.income_czk) if se.active else Decimal(0)
        kc_vyd7 = Decimal(0)
        if se.active:
            kc_vyd7 = compute_pr7_expenses(
                kc_prij7,
                se.expense_method,
                se.flat_rate_pct,
                Decimal(se.actual_expenses_czk or 0),
                tax_year,
            )
        kc_zd7 = max(kc_prij7 - kc_vyd7, Decimal(0))

        # §8 Capital income
        ci = data.capital_income
        kc_zakldan8_gross = Decimal(0)
        foreign_tax_8 = Decimal(0)
        if ci.active:
            for item in ci.items:
                kc_zakldan8_gross += Decimal(item.income_czk)
                foreign_tax_8 += Decimal(item.foreign_tax_czk)
        kc_zd8 = max(kc_zakldan8_gross, Decimal(0))

        # §10 Other income
        oi = data.other_income
        kc_prij10_total = Decimal(0)
        kc_vyd10_total = Decimal(0)
        other_income_rows: list[OtherIncomeItemData] = []
        if oi.active:
            for item in oi.items:
                inc = Decimal(item.income_czk)
                exp = Decimal(item.expenses_czk)
                # §10 losses in one sub-category do NOT offset gains in another.
                # E.g. securities (type D) losses cannot reduce "other" (type F) income.
                # Each row's diff is floored at 0 independently.
                # (§10 odst. 4 zákona č. 586/1992 Sb. — ztráta z §10 nelze přenést)
                diff = max(inc - exp, Decimal(0))
                kc_prij10_total += inc
                kc_vyd10_total += exp
                other_income_rows.append(OtherIncomeItemData(
                    label=item.label,
                    type_code=item.type_code,
                    income=_floor(inc),
                    expenses=_floor(exp),
                    diff=_floor(diff),
                ))
        # §10 ZD = sum of per-row diffs (each floored at 0); losses in one type
        # cannot cross-offset gains in another type.
        kc_zd10 = sum(
            max(Decimal(row.diff), Decimal(0)) for row in other_income_rows
        )

        # Non-§6 net (for loss cap check)
        # Floor each dílčí ZD before summing (§146 DŘ – whole CZK rounding)
        non_sec6_net = Decimal(_floor(kc_zd7)) + Decimal(_floor(kc_zd8)) + Decimal(_floor(kc_zd10))

        # §34 Loss carryover
        lc = data.loss_carryover
        kc_ztrata2 = Decimal(0)
        if lc.active and lc.apply_this_year > 0:
            kc_ztrata2 = compute_loss_34(lc.apply_this_year, non_sec6_net)

        # Total ZD (aggregate) – use floored values
        kc_uhrn = non_sec6_net
        # kc_zakldan = §6 + §7+§8+§9+§10 (adjusted)
        # If non-§6 is negative (should be 0 after flooring), use only §6
        kc_zakldan = kc_zd6 + max(kc_uhrn - kc_ztrata2, Decimal(0))
        kc_zakldan23 = max(kc_zakldan, kc_zd6)  # cannot go below §6 base

        # §15 Deductions
        ded = data.deductions
        kc_op15_12 = Decimal(0)
        if ded.pension.active:
            kc_op15_12 = compute_nz_penz(
                ded.pension.total_contributions,
                tax_year,
                ded.pension.override_deductible,
            )

        kc_op28_5 = Decimal(0)
        if ded.mortgage_interest.active:
            kc_op28_5 = compute_nz_urok(
                ded.mortgage_interest.interest_paid,
                ded.mortgage_interest.loan_year,
                tax_year,
            )

        kc_op15_13 = Decimal(0)
        if ded.life_insurance.active:
            kc_op15_13 = Decimal(ded.life_insurance.amount)

        kc_op15_inpr = Decimal(0)
        if ded.dip.active:
            kc_op15_inpr = Decimal(ded.dip.amount)

        kc_op15_8 = Decimal(0)
        if ded.donations.active:
            kc_op15_8 = Decimal(ded.donations.amount)

        kc_odcelk = kc_op15_12 + kc_op28_5 + kc_op15_13 + kc_op15_inpr + kc_op15_8

        # ZD after deductions
        kc_zdsniz_raw = kc_zakldan23 - kc_odcelk
        kc_zdsniz = max(kc_zdsniz_raw, Decimal(0))

        # Round ZD down to 100 CZK
        kc_zdzaokr = Decimal(_round_down_100(kc_zdsniz))

        # §16 Tax
        da_dan16_raw = compute_tax(kc_zdzaokr, tax_year)
        da_dan16 = Decimal(_floor(da_dan16_raw))

        # §35ba Basic credits
        sl_pop = Decimal(SL_POP.get(year_key, 30840))
        uhrn_slevy35ba = sl_pop  # add spouse etc. if applicable
        da_slevy35ba = uhrn_slevy35ba

        # §35c Child credits
        total_child_credit = Decimal(0)
        m_deti = m_deti2 = m_deti3 = 0
        for child in data.children:
            total_child_credit += compute_child_credit(
                child.months_1st_child,
                child.months_2nd_child,
                child.months_3rd_child,
                tax_year,
            )
            m_deti += child.months_1st_child
            m_deti2 += child.months_2nd_child
            m_deti3 += child.months_3rd_child

        da_slevy35c = Decimal(_floor(total_child_credit))

        # Total credits (basic + children)
        total_credits = da_slevy35ba + da_slevy35c

        # Foreign tax credit (§38f prostý zápočet)
        # Ceiling formula per country: min(foreign_tax, (foreign_income / zd_rounded) * dan)
        # Uses kc_zdzaokr (ZD after §15 deductions, rounded to 100) as the denominator —
        # this matches the STORMWARE computation and §38f odst. 2 wording.
        da_slezap = Decimal(0)
        if foreign_tax_8 > 0 and kc_zdzaokr > 0:
            da_slezap = compute_foreign_credit_ceiling(
                kc_zakldan8_gross, foreign_tax_8, kc_zdzaokr, da_dan16, tax_year
            )
            da_slezap = Decimal(_floor(da_slezap))

        # Tax after §35ba + §35c – floor to 0
        dan_po_sleve = da_dan16 - uhrn_slevy35ba - total_child_credit - da_slezap
        dan_po_sleve = max(dan_po_sleve, Decimal(0))

        # Daňový bonus: if credits > tax → bonus is negative remaining
        kc_dan_po_db_raw = da_dan16 - uhrn_slevy35ba - da_slezap
        kc_dan_po_db = max(Decimal(_floor(kc_dan_po_db_raw)), Decimal(0))

        # Remaining to pay = final tax − employer withholdings
        # (positive = must pay, negative = refund)
        kc_zbyvpred = _floor(dan_po_sleve) - total_tax_withheld

        # kc_dan_celk = final tax due
        kc_dan_celk = _floor(dan_po_sleve)

        # kc_dazvyhod = total child credit
        kc_dazvyhod = _floor(da_slevy35c)

        # kc_slevy35c: bonus paid out (if credits exceed tax)
        bonus = total_credits - da_dan16 - da_slezap
        kc_slevy35c = max(_floor(bonus), 0)

        # kc_op15_1a: total §15 deductions
        kc_op15_1a = _floor(kc_odcelk)

        # ------------------------------------------------------------------ #
        # 3. Run warnings (now we have all values)                            #
        # ------------------------------------------------------------------ #
        all_warnings = run_all_checks(
            data=data,
            non_sec6_net=non_sec6_net,
            total_credits=total_credits,
            gross_tax=da_dan16,
            zd_rounded=kc_zdzaokr,
        )

        # ------------------------------------------------------------------ #
        # 4. Print warnings                                                   #
        # ------------------------------------------------------------------ #
        if all_warnings:
            _print_warnings(all_warnings)

        errors = [w for w in all_warnings if w.severity == Severity.ERROR]
        if errors:
            console.print(
                f"\n[bold red]Aborting: {len(errors)} ERROR(s) must be fixed.[/bold red]"
            )
            return 1

        # ------------------------------------------------------------------ #
        # 5. Populate TaxData                                                 #
        # ------------------------------------------------------------------ #
        employers_data = [
            EmployerData(
                name=e.employer,
                income=e.income,
                tax_withheld=e.tax_withheld,
            )
            for e in data.employment
        ]

        children_data = [
            ChildData(
                first_name=c.first_name,
                last_name=c.last_name,
                birth_number=c.birth_number,
                pocmes=c.months_1st_child,
                pocmes2=c.months_2nd_child,
                pocmes3=c.months_3rd_child,
            )
            for c in data.children
        ]

        loss_rows: list[LossRowData] = []
        if lc.active and lc.apply_this_year > 0:
            remaining = lc.original_loss - lc.previously_applied - _floor(kc_ztrata2)
            loss_rows.append(LossRowData(
                origin_year=lc.origin_year or 0,
                original_loss=lc.original_loss,
                prev_applied=lc.previously_applied,
                applied_this_year=_floor(kc_ztrata2),
                remaining=max(remaining, 0),
            ))

        att_number = 1
        attachments_data: list[AttachmentData] = []
        for att in data.attachments:
            content = load_attachment_b64(att.path)
            attachments_data.append(AttachmentData(
                code=att.code,
                filename=att.filename,
                content_b64=content,
                number=att_number,
            ))
            att_number += 1

        # Attachment flags
        potv_zam = 1 if data.employment else 0
        potv_penpri = 1 if (ded.pension.active and ded.pension.total_contributions > 0) else 0
        priloha1 = 1 if se.active else 0
        priloha2 = 1 if (oi.active and any(i.type_code == "D" for i in oi.items)) else 0
        pril_ztraty = 1 if (lc.active and lc.apply_this_year > 0) else 0
        priloh_celk = len(data.attachments)

        td = TaxData(
            tax_year=tax_year,
            form_type=data.meta.form_type,
            c_ufo_cil=data.taxpayer.c_ufo,
            zdobd_od=f"1.1.{tax_year}",
            zdobd_do=f"31.12.{tax_year}",

            # taxpayer
            dic=data.taxpayer.dic,
            rod_c=data.taxpayer.dic,  # for FO, rod_c = DIČ
            c_pracufo=data.taxpayer.c_pracufo,
            prijmeni=data.taxpayer.prijmeni,
            jmeno=data.taxpayer.jmeno,
            titul=data.taxpayer.titul,
            dat_nar=data.taxpayer.dat_nar,
            ulice=data.taxpayer.ulice,
            c_pop=data.taxpayer.c_pop,
            psc=data.taxpayer.psc,
            naz_obce=data.taxpayer.obec,
            stat=data.taxpayer.stat,
            st_prislus=data.taxpayer.st_prislus,
            email=data.taxpayer.email,

            # VetaD totals
            kc_op15_1a=kc_op15_1a,
            kc_dazvyhod=kc_dazvyhod,
            kc_slevy35c=kc_slevy35c,
            # kc_zalzavc = zálohy zaplacené zaměstnavatelem = total tax withheld
            # (NOT credits_applied; those are slevy, a different field)
            kc_zalzavc=total_tax_withheld,
            kc_zbyvpred=kc_zbyvpred,
            kc_dan_po_db=kc_dan_po_db,
            kc_dan_celk=kc_dan_celk,
            uhrn_slevy35ba=_floor(uhrn_slevy35ba),
            da_celod13=0,
            da_slevy35ba=_floor(da_slevy35ba),
            da_slevy35c=_floor(da_slevy35c),
            da_slezap=_floor(da_slezap),
            m_deti=m_deti,
            m_deti2=m_deti2,
            m_deti3=m_deti3,

            # VetaO
            kc_zakldan=_floor(kc_zakldan),
            kc_zakldan23=_floor(kc_zakldan23),
            kc_zd6=_floor(kc_zd6),
            kc_zd6p=_floor(kc_zd6),
            kc_prij6=total_emp_income,
            kc_zakldan8=_floor(kc_zakldan8_gross),
            kc_zd7=_floor(kc_zd7),
            kc_zd10=_floor(kc_zd10),
            celk_sl4=_floor(kc_ztrata2),
            celk_sl5=_floor(kc_ztrata2),
            kc_uhrn=_floor(kc_uhrn),
            kc_ztrata2=_floor(kc_ztrata2),

            # VetaS
            kc_zdsniz=_floor(kc_zdsniz),
            kc_zdzaokr=int(kc_zdzaokr),
            kc_op15_12=_floor(kc_op15_12),
            kc_odcelk=_floor(kc_odcelk),
            da_dan16=_floor(da_dan16),
            kc_op28_5=_floor(kc_op28_5),
            kc_op15_8=_floor(kc_op15_8),
            kc_op15_13=_floor(kc_op15_13),
            kc_op15_inpr=_floor(kc_op15_inpr),

            # VetaT
            kc_prij7=_floor(kc_prij7),
            kc_vyd7=_floor(kc_vyd7),
            kc_hosp_rozd=_floor(kc_prij7 - kc_vyd7),
            kc_zd7p=_floor(kc_zd7),
            celk_pr_prij7=_floor(kc_prij7),
            celk_pr_vyd7=_floor(kc_vyd7),
            pr_prij7=_floor(kc_prij7),
            pr_vyd7=_floor(kc_vyd7),
            c_nace=se.nace_code or "",
            pr_sazba=se.flat_rate_pct or 60,
            m_podnik=se.months if se.active else 0,

            # VetaV / VetaJ
            kc_prij10=_floor(kc_prij10_total),
            kc_vyd10=_floor(kc_vyd10_total),
            kc_zd10p=_floor(kc_zd10),
            uhrn_prijmy10=_floor(kc_prij10_total),
            uhrn_vydaje10=_floor(kc_vyd10_total),
            uhrn_rozdil10=_floor(kc_zd10),

            # VetaW
            da_zazahr=_floor(da_slezap),
            uhrn_uzndan=_floor(da_slezap),
            uhrn_neuzndan=_floor(max(foreign_tax_8 - da_slezap, Decimal(0))),

            # VetaN
            kc_preplatek=abs(kc_zbyvpred) if kc_zbyvpred < 0 else 0,
            zp_vrac="U",
            zvp_c_komds=data.bank_account.account_number if data.bank_account else "",
            zvp_k_bank=data.bank_account.bank_code if data.bank_account else "",
            zvp_naz_bank=data.bank_account.bank_name if data.bank_account else "",

            # VetaB
            priloha1=priloha1,
            priloha2=priloha2,
            potv_zam=potv_zam,
            potv_penpri=potv_penpri,
            pril3_samlist=0,
            pril_ztraty=pril_ztraty,
            seznam=1 if (ci.active and ci.items) else 0,
            priloh_celk=priloh_celk,

            # sub-lists
            children=children_data,
            employers=employers_data,
            other_income_items=other_income_rows,
            loss_rows=loss_rows,
            attachments=attachments_data,
        )

        # ------------------------------------------------------------------ #
        # 6. Build XML                                                        #
        # ------------------------------------------------------------------ #
        console.print("[bold cyan]Building XML...[/bold cyan]")
        xml_bytes = build_xml(td)

        # ------------------------------------------------------------------ #
        # 7. XSD validation                                                   #
        # ------------------------------------------------------------------ #
        if not skip_xsd:
            console.print("[bold cyan]Validating against XSD...[/bold cyan]")
            # Write to a temp location for the validator
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(xml_bytes)

            validator = TaxValidator()
            result = validator.validate(output_path, "DPFDP7")
            validator.print_result(result, output_path)

            if not result.valid:
                console.print("[red]XSD validation failed. XML written but may be invalid.[/red]")
                return 1
        else:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(xml_bytes)

        console.print(f"[green]✓ XML written to {output_path}[/green]")

        # ------------------------------------------------------------------ #
        # 8. Audit report                                                     #
        # ------------------------------------------------------------------ #
        if audit:
            report_path = audit_output or output_path.with_suffix(".audit.md")
            _write_audit(td, data, all_warnings, report_path)
            console.print(f"[green]✓ Audit report written to {report_path}[/green]")

        # ------------------------------------------------------------------ #
        # 9. Summary                                                          #
        # ------------------------------------------------------------------ #
        _print_summary(td, kc_zbyvpred)

        return 0


def _print_warnings(warnings: list[TaxWarning]) -> None:
    """Print all warnings to the console with colour-coded severity."""
    table = Table(title="Warnings & Notices", show_header=True, show_lines=True)
    table.add_column("ID", style="bold", width=8)
    table.add_column("Severity", width=10)
    table.add_column("Message (EN)")
    table.add_column("§ Citation", style="dim")

    for w in warnings:
        if w.severity == Severity.ERROR:
            sev_str = "[bold red]ERROR[/bold red]"
        elif w.severity == Severity.WARNING:
            sev_str = "[bold yellow]WARNING[/bold yellow]"
        else:
            sev_str = "[cyan]INFO[/cyan]"
        table.add_row(w.id, sev_str, w.message_en, w.citation)

    console.print(table)


def _print_summary(td: TaxData, kc_zbyvpred: int) -> None:
    """Print a concise calculation summary table."""
    table = Table(title="Calculation Summary", show_header=True)
    table.add_column("Line", style="cyan", min_width=30)
    table.add_column("Amount (CZK)", justify="right", style="bold")

    def row(label: str, value: int) -> None:
        table.add_row(label, f"{value:,}")

    row("§6 Gross income (employment)", td.kc_prij6)
    row("§6 Tax base (dílčí ZD)", td.kc_zd6)
    row("§7 Income", td.kc_prij7)
    row("§7 Expenses", td.kc_vyd7)
    row("§7 Tax base (dílčí ZD)", td.kc_zd7)
    row("§8 Capital income", td.kc_zakldan8)
    row("§10 Other income", td.kc_prij10)
    row("§10 Expenses", td.kc_vyd10)
    row("§10 Tax base (dílčí ZD)", td.kc_zd10)
    row("Loss carryover applied (§34)", td.kc_ztrata2)
    row("Total ZD (aggregate)", td.kc_zakldan)
    row("Total deductions (§15)", td.kc_odcelk)
    row("ZD after deductions", td.kc_zdsniz)
    row("ZD rounded (§16)", td.kc_zdzaokr)
    row("§16 Tax (before credits)", td.da_dan16)
    row("§35ba Credits (basic etc.)", td.da_slevy35ba)
    row("§35c Child credits", td.da_slevy35c)
    row("Foreign tax credit (§38f)", td.da_slezap)
    row("Final tax liability", td.kc_dan_celk)
    row("Tax already paid (employer)", sum(e.tax_withheld for e in td.employers))

    refund_label = "Refund (-) / Additional payment (+)"
    table.add_row(
        f"[bold]{refund_label}[/bold]",
        f"[{'red' if kc_zbyvpred > 0 else 'green'}]{kc_zbyvpred:,}[/{'red' if kc_zbyvpred > 0 else 'green'}]",
    )

    console.print(table)


def _write_audit(
    td: TaxData,
    data: TaxReturnInput,
    warnings: list[TaxWarning],
    path: Path,
) -> None:
    """Write a Markdown audit report.

    Args:
        td:       Populated TaxData used for XML generation.
        data:     Original parsed YAML input.
        warnings: All warnings produced during the run.
        path:     Output path for the .md file.
    """
    lines = [
        f"# DPFDP7 Audit Report – {data.meta.tax_year}",
        "",
        f"**Taxpayer:** {data.taxpayer.prijmeni} {data.taxpayer.jmeno}",
        f"**DIČ:** {data.taxpayer.dic}",
        f"**Filing type:** {data.meta.form_type}",
        "",
        "## Calculation Summary",
        "",
        "| Line | Amount (CZK) |",
        "| --- | --- |",
        f"| §6 Gross income | {td.kc_prij6:,} |",
        f"| §6 Tax base | {td.kc_zd6:,} |",
        f"| §7 Income | {td.kc_prij7:,} |",
        f"| §7 Expenses | {td.kc_vyd7:,} |",
        f"| §7 Tax base | {td.kc_zd7:,} |",
        f"| §8 Capital income | {td.kc_zakldan8:,} |",
        f"| §10 Other income | {td.kc_prij10:,} |",
        f"| §10 Tax base | {td.kc_zd10:,} |",
        f"| Loss carryover (§34) | {td.kc_ztrata2:,} |",
        f"| Total ZD | {td.kc_zakldan:,} |",
        f"| Total deductions | {td.kc_odcelk:,} |",
        f"| ZD after deductions | {td.kc_zdsniz:,} |",
        f"| ZD rounded | {td.kc_zdzaokr:,} |",
        f"| §16 Tax | {td.da_dan16:,} |",
        f"| §35ba Credits | {td.da_slevy35ba:,} |",
        f"| §35c Child credits | {td.da_slevy35c:,} |",
        f"| Foreign credit (§38f) | {td.da_slezap:,} |",
        f"| Final tax | {td.kc_dan_celk:,} |",
        f"| Remaining to pay | {td.kc_zbyvpred:,} |",
        "",
        "## Warnings",
        "",
    ]

    if warnings:
        lines.append("| ID | Severity | Message | Citation |")
        lines.append("| --- | --- | --- | --- |")
        for w in warnings:
            msg = w.message_en.replace("|", "\\|")
            lines.append(f"| {w.id} | {w.severity.value} | {msg} | {w.citation} |")
    else:
        lines.append("_No warnings._")

    lines += [
        "",
        "## Employers",
        "",
        "| Employer | Income | Tax withheld |",
        "| --- | --- | --- |",
    ]
    for emp in td.employers:
        lines.append(f"| {emp.name} | {emp.income:,} | {emp.tax_withheld:,} |")

    if td.children:
        lines += [
            "",
            "## Children",
            "",
            "| Name | Birth # | m1 | m2 | m3 |",
            "| --- | --- | --- | --- | --- |",
        ]
        for c in td.children:
            lines.append(
                f"| {c.first_name} {c.last_name} | {c.birth_number} | "
                f"{c.pocmes} | {c.pocmes2} | {c.pocmes3} |"
            )

    path.write_text("\n".join(lines), encoding="utf-8")
