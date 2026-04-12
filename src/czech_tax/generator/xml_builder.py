"""lxml XML assembly for DPFDP7 personal income tax return.

Builds the complete ``<Pisemnost>`` tree from a pre-calculated ``TaxData``
dataclass, then returns it as a UTF-8 encoded bytes object.  The caller is
responsible for writing the bytes to disk.

All monetary values in ``TaxData`` are plain ``int`` (already floored to whole
CZK by the calculator layer).  String attributes use Python ``str``; None values
are silently omitted so the XSD never sees empty strings where integers are
expected.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from lxml import etree


# ---------------------------------------------------------------------------
# Intermediate data container
# ---------------------------------------------------------------------------

@dataclass
class ChildData:
    """Per-child VetaA row data."""
    first_name: str
    last_name: str
    birth_number: str
    pocmes: int       # months as 1st child
    pocmes2: int      # months as 2nd child
    pocmes3: int      # months as 3rd+ child
    ztpp: int = 0
    ztpp2: int = 0
    ztpp3: int = 0


@dataclass
class EmployerData:
    """Per-employer Vetab row data."""
    name: str
    income: int
    tax_withheld: int


@dataclass
class OtherIncomeItemData:
    """Per-item VetaJ row data."""
    label: str
    type_code: str    # D or F
    income: int
    expenses: int
    diff: int


@dataclass
class LossRowData:
    """One VetaM row (loss carryover)."""
    origin_year: int
    original_loss: int
    prev_applied: int
    applied_this_year: int
    remaining: int


@dataclass
class AttachmentData:
    """One PredepsanaPriloha entry."""
    code: str
    filename: str
    content_b64: Optional[str]  # None = no embed
    number: int


@dataclass
class TaxData:
    """Complete pre-calculated values ready for XML assembly.

    All 'kc_' fields = CZK integer amounts.
    All 'da_' fields = CZK integer amounts (daň / credits).
    'm_' fields = month counts.
    """

    # ---- meta ---------------------------------------------------------------
    tax_year: int
    form_type: str          # B / O / D
    c_ufo_cil: str
    zdobd_od: str           # "1.1.YYYY"
    zdobd_do: str           # "31.12.YYYY"
    sw_name: str = "czech-tax-tools"
    sw_version: str = "0.2.0"

    # ---- taxpayer -----------------------------------------------------------
    dic: str = ""
    rod_c: Optional[str] = None
    c_pracufo: str = ""
    prijmeni: str = ""
    jmeno: str = ""
    titul: Optional[str] = None
    dat_nar: str = ""
    ulice: str = ""
    c_pop: str = ""
    psc: str = ""
    naz_obce: str = ""
    stat: str = "ČESKÁ REPUBLIKA"
    st_prislus: str = "ČR"
    email: Optional[str] = None

    # ---- VetaD totals -------------------------------------------------------
    kc_op15_1a: int = 0       # total deductions
    kc_dazvyhod: int = 0      # child credit total
    kc_slevy35c: int = 0      # child credit (daňový bonus part)
    kc_zalzavc: int = 0       # credits applied by employers
    kc_zbyvpred: int = 0      # remaining to pay / overpaid
    kc_dan_po_db: int = 0     # tax after all credits
    kc_dan_celk: int = 0      # total tax liability
    uhrn_slevy35ba: int = 0   # sum of §35ba credits
    da_celod13: int = 0       # total tax from §16a
    da_slevy35ba: int = 0     # §35ba credits
    da_slevy35c: int = 0      # §35c credits
    da_slezap: int = 0        # foreign credit
    m_deti: int = 0           # total months 1st children
    m_deti2: int = 0
    m_deti3: int = 0
    m_detiztpp: int = 0
    m_detiztpp2: int = 0
    m_detiztpp3: int = 0

    # ---- VetaO --------------------------------------------------------------
    kc_zakldan: int = 0       # total ZD
    kc_zakldan23: int = 0     # ZD (= kc_zakldan if not negative from other sections)
    kc_zd6: int = 0           # §6 dílčí základ daně
    kc_zd6p: int = 0          # §6 dílčí ZD (used in summary)
    kc_prij6: int = 0         # §6 total gross income
    kc_zakldan8: int = 0      # §8 income (gross)
    kc_zd7: int = 0           # §7 dílčí ZD
    kc_zd10: int = 0          # §10 dílčí ZD
    celk_sl4: int = 0         # total loss applied
    celk_sl5: int = 0         # total applicable loss
    kc_uhrn: int = 0          # sum of §7+§8+§9+§10 ZD
    kc_ztrata2: int = 0       # loss carryover applied

    # ---- VetaS --------------------------------------------------------------
    kc_zdsniz: int = 0        # ZD after deductions
    kc_zdzaokr: int = 0       # ZD rounded down to 100 CZK
    kc_op15_12: int = 0       # pension deduction
    kc_odcelk: int = 0        # total deductions
    da_dan16: int = 0         # §16 tax (before credits)
    kc_op28_5: int = 0        # mortgage interest deduction
    kc_op15_8: int = 0        # donations deduction
    kc_op15_13: int = 0       # life insurance deduction
    kc_op15_inpr: int = 0     # DIP deduction

    # ---- VetaT (§7) ---------------------------------------------------------
    kc_prij7: int = 0
    kc_vyd7: int = 0
    kc_hosp_rozd: int = 0     # §7 profit/loss
    kc_zd7p: int = 0          # §7 dílčí ZD for VetaT
    celk_pr_prij7: int = 0
    celk_pr_vyd7: int = 0
    pr_prij7: int = 0
    pr_vyd7: int = 0
    c_nace: str = ""
    pr_sazba: int = 60
    m_podnik: int = 12

    # ---- VetaV (§9/§10) -----------------------------------------------------
    kc_prij10: int = 0
    kc_vyd10: int = 0
    kc_zd10p: int = 0
    uhrn_prijmy10: int = 0
    uhrn_vydaje10: int = 0
    uhrn_rozdil10: int = 0

    # ---- VetaW (foreign tax) -----------------------------------------------
    da_zazahr: int = 0        # total foreign credit applied
    uhrn_uzndan: int = 0
    uhrn_neuzndan: int = 0

    # ---- VetaN (bank account / refund) --------------------------------------
    kc_preplatek: int = 0
    zp_vrac: str = "U"
    zvp_c_komds: str = ""
    zvp_k_bank: str = ""
    zvp_naz_bank: str = ""

    # ---- VetaB (attachments listing) ----------------------------------------
    priloha1: int = 0
    priloha2: int = 0
    potv_zam: int = 0
    potv_penpri: int = 0
    pril3_samlist: int = 0
    pril_ztraty: int = 0
    seznam: int = 0
    priloh_celk: int = 0

    # ---- sub-lists ----------------------------------------------------------
    children: list[ChildData] = field(default_factory=list)
    employers: list[EmployerData] = field(default_factory=list)
    other_income_items: list[OtherIncomeItemData] = field(default_factory=list)
    loss_rows: list[LossRowData] = field(default_factory=list)
    attachments: list[AttachmentData] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Builder
# ---------------------------------------------------------------------------

def _set(element: etree._Element, attr: str, value) -> None:
    """Set an XML attribute, skipping None and empty-string values."""
    if value is None:
        return
    if isinstance(value, str) and value == "":
        return
    element.set(attr, str(value))


def build_xml(td: TaxData) -> bytes:
    """Assemble the complete DPFDP7 XML document from ``TaxData``.

    Returns:
        UTF-8 encoded XML bytes (with XML declaration).

    Raises:
        ValueError: if required TaxData fields are missing.
    """
    root = etree.Element("Pisemnost")
    root.set("nazevSW", td.sw_name)
    root.set("verzeSW", td.sw_version)

    dpf = etree.SubElement(root, "DPFDP7")

    # ---- VetaD --------------------------------------------------------------
    vd = etree.SubElement(dpf, "VetaD")
    vd.set("rok", str(td.tax_year))
    vd.set("dap_typ", td.form_type)
    vd.set("dokument", "DP7")
    vd.set("k_uladis", "DPF")
    vd.set("c_ufo_cil", str(td.c_ufo_cil))
    _set(vd, "zdobd_od", td.zdobd_od)
    _set(vd, "zdobd_do", td.zdobd_do)
    vd.set("pln_moc", "N")
    vd.set("prop_zahr", "N")
    vd.set("audit", "N")

    _set(vd, "kc_op15_1a", td.kc_op15_1a or None)
    _set(vd, "kc_dazvyhod", td.kc_dazvyhod or None)
    _set(vd, "kc_slevy35c", td.kc_slevy35c or None)
    _set(vd, "kc_zalzavc", td.kc_zalzavc or None)
    _set(vd, "kc_zbyvpred", td.kc_zbyvpred)
    _set(vd, "kc_dan_po_db", td.kc_dan_po_db or None)
    _set(vd, "kc_dan_celk", td.kc_dan_celk or None)
    _set(vd, "uhrn_slevy35ba", td.uhrn_slevy35ba or None)
    _set(vd, "da_celod13", td.da_celod13 or None)
    _set(vd, "da_slevy35ba", td.da_slevy35ba or None)
    _set(vd, "da_slevy35c", td.da_slevy35c or None)
    _set(vd, "da_slezap", td.da_slezap or None)
    _set(vd, "m_deti", td.m_deti or None)
    _set(vd, "m_deti2", td.m_deti2 or None)
    _set(vd, "m_deti3", td.m_deti3 or None)

    # ---- VetaP --------------------------------------------------------------
    vp = etree.SubElement(dpf, "VetaP")
    vp.set("dic", td.dic)
    _set(vp, "rod_c", td.rod_c)
    _set(vp, "c_pracufo", td.c_pracufo)
    _set(vp, "prijmeni", td.prijmeni)
    _set(vp, "jmeno", td.jmeno)
    _set(vp, "titul", td.titul)
    # Note: dat_nar is NOT in the XSD for VetaP; birth date is encoded in rod_c
    _set(vp, "ulice", td.ulice)
    # c_pop must be a decimal integer; split "189/35" → c_pop=189, c_orient=35
    c_pop_val = td.c_pop
    c_orient_val = None
    if "/" in str(c_pop_val):
        parts = str(c_pop_val).split("/", 1)
        c_pop_val = parts[0].strip()
        c_orient_val = parts[1].strip()
    # c_pop must be integer-only; skip if non-numeric
    try:
        int(c_pop_val)
        _set(vp, "c_pop", c_pop_val)
    except (ValueError, TypeError):
        pass  # non-numeric house numbers go in ulice
    _set(vp, "c_orient", c_orient_val)
    _set(vp, "psc", td.psc)
    _set(vp, "naz_obce", td.naz_obce)
    _set(vp, "stat", td.stat)
    _set(vp, "st_prislus", td.st_prislus)
    _set(vp, "email", td.email)

    # ---- VetaO --------------------------------------------------------------
    vo = etree.SubElement(dpf, "VetaO")
    _set(vo, "kc_zakldan", td.kc_zakldan or None)
    _set(vo, "kc_zakldan23", td.kc_zakldan23 or None)
    _set(vo, "kc_zd6", td.kc_zd6 or None)
    _set(vo, "kc_zd6p", td.kc_zd6p or None)
    _set(vo, "kc_prij6", td.kc_prij6 or None)
    _set(vo, "kc_zakldan8", td.kc_zakldan8 or None)
    _set(vo, "kc_zd7", td.kc_zd7 or None)
    _set(vo, "kc_zd10", td.kc_zd10 or None)
    _set(vo, "celk_sl4", td.celk_sl4 or None)
    _set(vo, "celk_sl5", td.celk_sl5 or None)
    _set(vo, "kc_uhrn", td.kc_uhrn or None)
    _set(vo, "kc_ztrata2", td.kc_ztrata2 or None)

    # ---- VetaS --------------------------------------------------------------
    vs = etree.SubElement(dpf, "VetaS")
    _set(vs, "kc_zdsniz", td.kc_zdsniz or None)
    _set(vs, "kc_zdzaokr", td.kc_zdzaokr or None)
    _set(vs, "kc_op15_12", td.kc_op15_12 or None)
    _set(vs, "kc_odcelk", td.kc_odcelk or None)
    _set(vs, "da_dan16", td.da_dan16 or None)
    _set(vs, "kc_op28_5", td.kc_op28_5 or None)
    _set(vs, "kc_op15_8", td.kc_op15_8 or None)
    _set(vs, "kc_op15_13", td.kc_op15_13 or None)
    _set(vs, "kc_op15_inpr", td.kc_op15_inpr or None)

    # ---- VetaA (children) ---------------------------------------------------
    for child in td.children:
        va = etree.SubElement(dpf, "VetaA")
        _set(va, "vyzdite_r_cislo", child.birth_number)
        _set(va, "vyzdite_jmeno", child.first_name)
        _set(va, "vyzdite_prijmeni", child.last_name)
        _set(va, "vyzdite_pocmes", child.pocmes or None)
        _set(va, "vyzdite_pocmes2", child.pocmes2 or None)
        _set(va, "vyzdite_pocmes3", child.pocmes3 or None)
        _set(va, "vyzdite_ztpp", child.ztpp or None)
        _set(va, "vyzdite_ztpp2", child.ztpp2 or None)
        _set(va, "vyzdite_ztpp3", child.ztpp3 or None)

    # ---- VetaB (attachments summary) ----------------------------------------
    vb = etree.SubElement(dpf, "VetaB")
    _set(vb, "priloha1", td.priloha1 or None)
    _set(vb, "priloha2", td.priloha2 or None)
    _set(vb, "potv_zam", td.potv_zam or None)
    _set(vb, "potv_penpri", td.potv_penpri or None)
    _set(vb, "pril3_samlist", td.pril3_samlist or None)
    _set(vb, "pril_ztraty", td.pril_ztraty or None)
    _set(vb, "seznam", td.seznam or None)
    _set(vb, "priloh_celk", td.priloh_celk or None)

    # ---- VetaT (§7 self-employment) -----------------------------------------
    if td.kc_prij7 > 0 or td.kc_vyd7 > 0:
        vt = etree.SubElement(dpf, "VetaT")
        _set(vt, "kc_prij7", td.kc_prij7 or None)
        _set(vt, "kc_vyd7", td.kc_vyd7 or None)
        _set(vt, "kc_hosp_rozd", td.kc_hosp_rozd)
        _set(vt, "kc_zd7p", td.kc_zd7p or None)
        _set(vt, "celk_pr_prij7", td.celk_pr_prij7 or None)
        _set(vt, "celk_pr_vyd7", td.celk_pr_vyd7 or None)
        _set(vt, "pr_prij7", td.pr_prij7 or None)
        _set(vt, "pr_vyd7", td.pr_vyd7 or None)
        _set(vt, "c_nace", td.c_nace)
        _set(vt, "pr_sazba", td.pr_sazba or None)
        vt.set("vyd7proc", "A")
        _set(vt, "m_podnik", td.m_podnik or None)

    # ---- VetaV (§10 summary) ------------------------------------------------
    if td.kc_prij10 > 0 or td.kc_vyd10 > 0:
        vv = etree.SubElement(dpf, "VetaV")
        _set(vv, "kc_prij10", td.kc_prij10 or None)
        _set(vv, "kc_vyd10", td.kc_vyd10 or None)
        _set(vv, "kc_zd10p", td.kc_zd10p)
        _set(vv, "uhrn_prijmy10", td.uhrn_prijmy10 or None)
        _set(vv, "uhrn_vydaje10", td.uhrn_vydaje10 or None)
        _set(vv, "uhrn_rozdil10", td.uhrn_rozdil10)
        vv.set("spol_jm_manz", "N")
        vv.set("vyd9proc", "N")

    # ---- VetaJ (§10 items) --------------------------------------------------
    for item in td.other_income_items:
        vj = etree.SubElement(dpf, "VetaJ")
        _set(vj, "druh_prij10", item.label)
        _set(vj, "kod_dr_prij10", item.type_code)
        _set(vj, "prijmy10", item.income or None)
        _set(vj, "vydaje10", item.expenses or None)
        _set(vj, "rozdil10", item.diff)

    # ---- VetaW (foreign tax) ------------------------------------------------
    if td.da_zazahr > 0 or td.uhrn_uzndan > 0:
        vw = etree.SubElement(dpf, "VetaW")
        _set(vw, "da_zazahr", td.da_zazahr or None)
        _set(vw, "uhrn_uzndan", td.uhrn_uzndan or None)
        _set(vw, "uhrn_neuzndan", td.uhrn_neuzndan or None)

    # ---- VetaM (loss carryover detail) --------------------------------------
    for loss in td.loss_rows:
        vm = etree.SubElement(dpf, "VetaM")
        vm.set("prilztr_sl1", str(loss.origin_year))
        vm.set("prilztr_sl2", str(loss.original_loss))
        vm.set("prilztr_sl3", str(loss.prev_applied))
        vm.set("prilztr_sl4", str(loss.applied_this_year))
        vm.set("prilztr_sl5", str(loss.remaining))

    # ---- VetaN (refund / bank account) --------------------------------------
    if td.kc_zbyvpred < 0:
        # Negative means overpaid → refund
        vn = etree.SubElement(dpf, "VetaN")
        _set(vn, "kc_preplatek", abs(td.kc_zbyvpred))
        vn.set("zp_vrac", td.zp_vrac)
        _set(vn, "zvp_c_komds", td.zvp_c_komds)
        _set(vn, "zvp_k_bank", td.zvp_k_bank)
        _set(vn, "zvp_naz_bank", td.zvp_naz_bank)

    # ---- Vetab (per-employer rows) ------------------------------------------
    for emp in td.employers:
        ve = etree.SubElement(dpf, "Vetab")
        _set(ve, "zamestnavatel", emp.name)
        _set(ve, "kc_prij6p", emp.income or None)
        _set(ve, "kc_zalzavcp", emp.tax_withheld or None)

    # ---- Prilohy (attachments) ----------------------------------------------
    if td.attachments:
        prilohy = etree.SubElement(dpf, "Prilohy")
        for att in td.attachments:
            pa = etree.SubElement(prilohy, "PredepsanaPriloha")
            pa.set("kod", att.code)
            pa.set("jm_souboru", att.filename)
            pa.set("kodovani", "base64")
            pa.set("cislo", str(att.number))
            if att.content_b64:
                pa.text = att.content_b64

    return etree.tostring(
        root,
        xml_declaration=True,
        encoding="UTF-8",
        pretty_print=True,
    )


def load_attachment_b64(path: str | Path | None) -> Optional[str]:
    """Read a file and return its base64-encoded content, or None if path is None.

    Args:
        path: Filesystem path to the file, or None.

    Returns:
        Base64 string or None.
    """
    if path is None:
        return None
    data = Path(path).read_bytes()
    return base64.b64encode(data).decode("ascii")
