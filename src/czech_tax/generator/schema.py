"""Pydantic v2 models for DPFDP7 YAML input.

Every field mirrors the YAML spec exactly.  All monetary amounts are int (CZK).
Pydantic validators enforce business rules where possible; the warning system
handles the remaining soft constraints.
"""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator


# ---------------------------------------------------------------------------
# Meta
# ---------------------------------------------------------------------------

class MetaModel(BaseModel):
    """Top-level filing metadata."""

    tax_year: int = Field(..., description="Tax year, e.g. 2024")
    form_type: Literal["B", "O", "D"] = Field(
        "B",
        description="B=řádné (original), O=opravné (corrective), D=dodatečné (supplementary)",
    )
    amendment_of: Optional[str] = Field(
        None, description="Path to the original XML when form_type is D"
    )


# ---------------------------------------------------------------------------
# Taxpayer
# ---------------------------------------------------------------------------

class TaxpayerModel(BaseModel):
    """Personal identification data of the taxpayer."""

    dic: str = Field(..., description="DIČ without 'CZ' prefix, e.g. '7001011234'")
    c_ufo: str = Field(..., description="FÚ (tax office) code, e.g. '454'")
    c_pracufo: str = Field(..., description="Pracoviště (branch) code, e.g. '2301'")
    prijmeni: str = Field(..., description="Surname / last name")
    jmeno: str = Field(..., description="Given name / first name")
    titul: Optional[str] = Field(None, description="Academic title, e.g. 'Ing.'")
    dat_nar: str = Field(..., description="Date of birth in DD.MM.YYYY format")
    ulice: str = Field(..., description="Street name")
    c_pop: str = Field(..., description="House number (číslo popisné/orientační)")
    obec: str = Field(..., description="Municipality name (naz_obce in XML)")
    psc: str = Field(..., description="Postal code (5 digits)")
    stat: str = Field("ČESKÁ REPUBLIKA", description="Country name")
    st_prislus: str = Field("ČR", description="State citizenship code")
    email: Optional[str] = Field(None, description="E-mail address")


# ---------------------------------------------------------------------------
# Employment (§6)
# ---------------------------------------------------------------------------

class EmployerModel(BaseModel):
    """One employer certificate (Potvrzení o zdanitelných příjmech)."""

    employer: str = Field(..., description="Employer name")
    income: int = Field(..., ge=0, description="Gross §6 income in CZK")
    tax_withheld: int = Field(..., ge=0, description="Advance tax withheld by employer")
    credits_applied: int = Field(
        0, ge=0, description="Child/other credits already applied by employer"
    )


# ---------------------------------------------------------------------------
# Self-employment (§7)
# ---------------------------------------------------------------------------

class SelfEmploymentModel(BaseModel):
    """Self-employment / OSVČ income (§7)."""

    active: bool = Field(False)
    nace_code: Optional[str] = Field(None, description="NACE/CZ-NACE activity code")
    months: int = Field(12, ge=1, le=12, description="Number of months active")
    income_czk: int = Field(0, ge=0, description="Total §7 gross income")
    expense_method: Literal["flat", "actual"] = Field(
        "flat", description="'flat' = paušální výdaje; 'actual' = skutečné výdaje"
    )
    flat_rate_pct: Optional[int] = Field(
        60,
        description="Paušál rate: 80 (agriculture/crafts), 60 (trade/business), "
                    "40 (other independent), 30 (rent)",
    )
    actual_expenses_czk: Optional[int] = Field(
        None, ge=0, description="Actual expenses when expense_method='actual'"
    )

    @model_validator(mode="after")
    def check_expense_fields(self) -> "SelfEmploymentModel":
        """Validate that the correct expense fields are supplied for the chosen method."""
        if self.expense_method == "flat":
            if self.flat_rate_pct not in (80, 60, 40, 30):
                raise ValueError(
                    f"flat_rate_pct must be 80, 60, 40, or 30; got {self.flat_rate_pct}"
                )
        else:
            if self.actual_expenses_czk is None:
                raise ValueError(
                    "actual_expenses_czk is required when expense_method='actual'"
                )
        return self


# ---------------------------------------------------------------------------
# Capital income (§8)
# ---------------------------------------------------------------------------

class CapitalIncomeItemModel(BaseModel):
    """One item of §8 capital income (e.g. P2P interest, dividends)."""

    source: str = Field(..., description="Source platform or institution name")
    type: str = Field(..., description="Type code, e.g. 'p2p_interest', 'dividend'")
    income_czk: int = Field(0, ge=0)
    expenses_czk: int = Field(0, ge=0)
    foreign_tax_czk: int = Field(0, ge=0, description="Foreign withholding tax in CZK")
    country_code: Optional[str] = Field(None, description="ISO 3166-1 alpha-2 country code")


class CapitalIncomeModel(BaseModel):
    """§8 capital income section."""

    active: bool = False
    items: list[CapitalIncomeItemModel] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Other income (§10)
# ---------------------------------------------------------------------------

class OtherIncomeItemModel(BaseModel):
    """One §10 other income item."""

    source: str = Field(..., description="Platform or counterparty name")
    label: str = Field(..., description="Free-text description for the tax form")
    type_code: Literal["D", "F"] = Field(
        "F",
        description="D=securities/crypto sales, F=other",
    )
    income_czk: int = Field(0, ge=0)
    expenses_czk: int = Field(0, ge=0)


class OtherIncomeModel(BaseModel):
    """§10 other income section."""

    active: bool = False
    items: list[OtherIncomeItemModel] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Loss carryover (§34)
# ---------------------------------------------------------------------------

class LossCarryoverModel(BaseModel):
    """Application of loss carryover from a prior year under §34 odst. 1."""

    active: bool = False
    origin_year: Optional[int] = Field(None, description="Year when the loss was created")
    original_loss: int = Field(0, ge=0, description="Original loss amount in CZK")
    previously_applied: int = Field(0, ge=0, description="Total already applied in prior years")
    apply_this_year: int = Field(
        0, ge=0, description="Amount to deduct this year (engine validates ≤ eligible base)"
    )


# ---------------------------------------------------------------------------
# Deductions (§15 / §34)
# ---------------------------------------------------------------------------

class PensionDeductionModel(BaseModel):
    """§15 odst. 5 – pension / DPS / penzijní připojištění deduction."""

    active: bool = False
    total_contributions: int = Field(0, ge=0, description="Total contributions paid in the year")
    override_deductible: Optional[int] = Field(
        None,
        ge=0,
        description="Use provider's certified deductible figure instead of auto-computed",
    )


class MortgageDeductionModel(BaseModel):
    """§15 odst. 3 – mortgage interest deduction."""

    active: bool = False
    interest_paid: int = Field(0, ge=0, description="Mortgage interest paid in CZK")
    loan_year: Optional[int] = Field(None, description="Year the mortgage was originated")


class SimpleDeductionModel(BaseModel):
    """Generic on/off deduction with an amount."""

    active: bool = False
    amount: int = Field(0, ge=0)


class DeductionsModel(BaseModel):
    """All §15 nezdanitelné části základu daně deductions."""

    pension: PensionDeductionModel = Field(default_factory=PensionDeductionModel)
    mortgage_interest: MortgageDeductionModel = Field(default_factory=MortgageDeductionModel)
    life_insurance: SimpleDeductionModel = Field(default_factory=SimpleDeductionModel)
    dip: SimpleDeductionModel = Field(
        default_factory=SimpleDeductionModel,
        description="Dlouhodobý investiční produkt (DIP)",
    )
    donations: SimpleDeductionModel = Field(default_factory=SimpleDeductionModel)


# ---------------------------------------------------------------------------
# Children (§35c)
# ---------------------------------------------------------------------------

class ChildModel(BaseModel):
    """One qualifying child for the daňové zvýhodnění (§35c) credit."""

    first_name: str
    last_name: str
    birth_number: str = Field(..., description="Rodné číslo without slash")
    months_1st_child: int = Field(0, ge=0, le=12, description="Months qualifying as 1st child")
    months_2nd_child: int = Field(0, ge=0, le=12, description="Months qualifying as 2nd child")
    months_3rd_child: int = Field(
        0, ge=0, le=12, description="Months qualifying as 3rd+ child"
    )


# ---------------------------------------------------------------------------
# Bank account
# ---------------------------------------------------------------------------

class BankAccountModel(BaseModel):
    """Refund bank account (§155 DŘ – žádost o vrácení přeplatku)."""

    account_number: str = Field(..., description="Account number (without bank code)")
    bank_code: str = Field(..., description="4-digit bank code")
    bank_name: str = Field(..., description="Bank name")


# ---------------------------------------------------------------------------
# Attachments
# ---------------------------------------------------------------------------

class AttachmentModel(BaseModel):
    """One predepsaná příloha (prescribed attachment)."""

    code: str = Field(..., description="Attachment code, e.g. 'PP_POTPENZ'")
    filename: str = Field(..., description="Original filename")
    path: Optional[str] = Field(None, description="Filesystem path to embed; None = list only")


# ---------------------------------------------------------------------------
# Root
# ---------------------------------------------------------------------------

class TaxReturnInput(BaseModel):
    """Root YAML model – complete personal income tax return input for one year."""

    meta: MetaModel
    taxpayer: TaxpayerModel
    employment: list[EmployerModel] = Field(default_factory=list)
    self_employment: SelfEmploymentModel = Field(default_factory=SelfEmploymentModel)
    capital_income: CapitalIncomeModel = Field(default_factory=CapitalIncomeModel)
    other_income: OtherIncomeModel = Field(default_factory=OtherIncomeModel)
    loss_carryover: LossCarryoverModel = Field(default_factory=LossCarryoverModel)
    deductions: DeductionsModel = Field(default_factory=DeductionsModel)
    children: list[ChildModel] = Field(default_factory=list)
    bank_account: Optional[BankAccountModel] = None
    attachments: list[AttachmentModel] = Field(default_factory=list)
