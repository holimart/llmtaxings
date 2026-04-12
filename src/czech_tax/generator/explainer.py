"""Field documentation registry for DPFDP7 YAML input fields.

``FIELD_DOCS`` maps YAML path strings (dot-separated, e.g.
``"deductions.pension.total_contributions"``) to ``FieldDoc`` objects that
contain rich metadata used for prompt building and the CLI ``--explain`` output.

Usage
-----
    from czech_tax.generator.explainer import FIELD_DOCS, print_all_fields, print_field

    print_all_fields()                   # rich table of all fields
    print_field("deductions.pension.total_contributions")   # one field detail
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from rich.console import Console
from rich.table import Table

console = Console()


@dataclass
class FieldDoc:
    """Complete documentation for one YAML input field."""

    title_cz: str
    title_en: str
    xml_element: str
    xml_attribute: str
    law_section: str
    description: str
    allowed_values: str
    thresholds: dict[str, str] = field(default_factory=dict)
    common_errors: list[str] = field(default_factory=list)
    source_document: str = ""


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

FIELD_DOCS: dict[str, FieldDoc] = {

    # ---- meta ---------------------------------------------------------------

    "meta.tax_year": FieldDoc(
        title_cz="Rok zdanění",
        title_en="Tax year",
        xml_element="VetaD",
        xml_attribute="rok",
        law_section="§38 odst. 1 zákona č. 586/1992 Sb.",
        description=(
            "Kalendářní rok, za který se podává daňové přiznání. "
            "Česká republika používá jako zdaňovací období kalendářní rok (1. 1. – 31. 12.). "
            "Pole 'rok' v XML musí odpovídat tomuto roku."
        ),
        allowed_values="2024, 2025",
        thresholds={"2024": "rok = 2024", "2025": "rok = 2025"},
        common_errors=[
            "Vložení roku následujícího, pokud lhůta ještě neuplynula",
            "Zapomenutí na správný formulář pro daný rok",
        ],
        source_document="Potvrzení o zdanitelných příjmech / vlastní záznamy",
    ),

    "meta.form_type": FieldDoc(
        title_cz="Typ daňového přiznání",
        title_en="Form type",
        xml_element="VetaD",
        xml_attribute="dap_typ",
        law_section="§135, §138, §141 zákon č. 280/2009 Sb. (daňový řád)",
        description=(
            "Rozlišuje původní (řádné), opravné a dodatečné přiznání.\n"
            "B = řádné (základní podání)\n"
            "O = opravné (podáno před uplynutím lhůty pro podání)\n"
            "D = dodatečné (podáno po lhůtě; musí být vyplněn kc_rozdil_dp)"
        ),
        allowed_values="B | O | D",
        common_errors=[
            "Záměna O (opravné) za D (dodatečné)",
            "Chybějící amendment_of cesta při form_type=D",
        ],
        source_document="Pokyny k vyplnění DAP",
    ),

    # ---- taxpayer -----------------------------------------------------------

    "taxpayer.dic": FieldDoc(
        title_cz="Daňové identifikační číslo (DIČ)",
        title_en="Tax identification number",
        xml_element="VetaP",
        xml_attribute="dic",
        law_section="§130 zákon č. 280/2009 Sb.",
        description=(
            "Daňové identifikační číslo bez prefixu 'CZ'. "
            "Pro fyzické osoby – rezidenty ČR se shoduje s rodným číslem (bez lomítka). "
            "Při prvním podání může být DIČ přiděleno až finančním úřadem."
        ),
        allowed_values="číselný řetězec 1–10 číslic bez 'CZ'",
        common_errors=[
            "Vložení 'CZ' prefixu – XML schéma ho odmítne",
            "Záměna DIČ za rodné číslo s lomítkem",
        ],
        source_document="Registrační doklad FÚ / datová schránka",
    ),

    "taxpayer.c_ufo": FieldDoc(
        title_cz="Kód finančního úřadu",
        title_en="Tax office code",
        xml_element="VetaD",
        xml_attribute="c_ufo_cil",
        law_section="§13 zákon č. 280/2009 Sb.",
        description=(
            "Číselný kód místně příslušného finančního úřadu. "
            "Místní příslušnost se řídí místem trvalého pobytu fyzické osoby v ČR. "
            "Seznam kódů: https://adisspr.mfcr.cz číselník UFO."
        ),
        allowed_values="4-ciferné číslo dle číselníku UFO",
        thresholds={},
        common_errors=["Záměna c_ufo (FÚ) a c_pracufo (pracoviště)"],
        source_document="Číselník finančních úřadů ADIS",
    ),

    "taxpayer.c_pracufo": FieldDoc(
        title_cz="Kód pracoviště finančního úřadu",
        title_en="Tax office branch code",
        xml_element="VetaP",
        xml_attribute="c_pracufo",
        law_section="§13 zákon č. 280/2009 Sb.",
        description=(
            "Číselný kód konkrétního pracoviště (detašovaného pracoviště) FÚ. "
            "Pracoviště je zpravidla určeno poštovní adresou místa pobytu poplatníka."
        ),
        allowed_values="4-ciferné číslo",
        common_errors=["Prohození c_ufo a c_pracufo"],
        source_document="Číselník pracovišť ADIS / webs FÚ",
    ),

    "taxpayer.dat_nar": FieldDoc(
        title_cz="Datum narození",
        title_en="Date of birth",
        xml_element="VetaP",
        xml_attribute="dat_nar",
        law_section="§38 zákon č. 280/2009 Sb.",
        description=(
            "Datum narození poplatníka ve formátu DD.MM.RRRR. "
            "Musí odpovídat rodičovskému rodného čísla (prvních 6 číslic = RRMMDD)."
        ),
        allowed_values="DD.MM.YYYY",
        common_errors=["Špatné pořadí dne/měsíce/roku", "Chybějící vedoucí nuly"],
        source_document="Občanský průkaz / pas",
    ),

    # ---- employment ---------------------------------------------------------

    "employment[].income": FieldDoc(
        title_cz="Hrubý příjem ze závislé činnosti",
        title_en="Gross §6 employment income",
        xml_element="Vetab",
        xml_attribute="kc_prij6p",
        law_section="§6 zákona č. 586/1992 Sb.",
        description=(
            "Hrubý příjem od jednoho zaměstnavatele za zdaňovací období v Kč. "
            "Přebírá se z řádku 1 (součet ř. 2., 4.) potvrzení zaměstnavatele. "
            "Zahrnuje mzdu, odměny, naturální plnění apod."
        ),
        allowed_values="nezáporné celé číslo (Kč)",
        common_errors=[
            "Vložení čisté mzdy místo hrubé",
            "Opomenutí příjmů od více zaměstnavatelů v roce",
        ],
        source_document="Potvrzení o zdanitelných příjmech ze závislé činnosti (vzor č. 33)",
    ),

    "employment[].tax_withheld": FieldDoc(
        title_cz="Sražená záloha na daň",
        title_en="Advance income tax withheld",
        xml_element="Vetab",
        xml_attribute="kc_zalzavcp",
        law_section="§38h zákona č. 586/1992 Sb.",
        description=(
            "Celková záloha na daň sražená zaměstnavatelem z příjmů poplatníka "
            "za zdaňovací období v Kč. Přebírá se z příslušného řádku potvrzení."
        ),
        allowed_values="nezáporné celé číslo (Kč)",
        common_errors=["Záměna s celkovou daní vs. zálohou"],
        source_document="Potvrzení o zdanitelných příjmech – sloupec 'sražené zálohy'",
    ),

    "employment[].credits_applied": FieldDoc(
        title_cz="Slevy uplatněné zaměstnavatelem",
        title_en="Credits already applied by employer",
        xml_element="VetaD",
        xml_attribute="kc_zalzavc",
        law_section="§35ba, §35c zákona č. 586/1992 Sb.",
        description=(
            "Výše slev na dani (např. daňové zvýhodnění na děti) uplatněných "
            "přímo zaměstnavatelem při výpočtu zálohy. Tato částka NESMÍ být "
            "znovu uplatněna v DAP (zabránění duplicitě)."
        ),
        allowed_values="nezáporné celé číslo (Kč)",
        common_errors=["Dvojí uplatnění – zaměstnavatel + DAP"],
        source_document="Potvrzení zaměstnavatele – řádek 'vyplacený daňový bonus'",
    ),

    # ---- self_employment ----------------------------------------------------

    "self_employment.income_czk": FieldDoc(
        title_cz="Příjmy ze samostatné výdělečné činnosti (§7)",
        title_en="Self-employment gross income",
        xml_element="VetaT",
        xml_attribute="kc_prij7",
        law_section="§7 zákona č. 586/1992 Sb.",
        description=(
            "Celkové příjmy ze živnosti, svobodného povolání nebo jiné SVC "
            "za zdaňovací období v Kč. Zahrnují i příjmy z autorských honorářů "
            "nad limit srážkové daně, příjmy z nájmu majetku vloženého do podnikání apod."
        ),
        allowed_values="nezáporné celé číslo (Kč)",
        thresholds={"2024": "VAT limit 2 000 000 Kč"},
        common_errors=[
            "Opomenutí příjmů z vedlejší SVC",
            "Záměna příjmů (§7) za základ daně (§7 − výdaje)",
        ],
        source_document="Vlastní evidence / fakturace",
    ),

    "self_employment.expense_method": FieldDoc(
        title_cz="Metoda uplatnění výdajů",
        title_en="Expense deduction method",
        xml_element="VetaT",
        xml_attribute="vyd7proc",
        law_section="§7 odst. 7 zákona č. 586/1992 Sb.",
        description=(
            "Volba mezi paušálními výdaji ('flat') a skutečnými výdaji ('actual').\n"
            "flat = paušální výdaje % z příjmů (A v XML = 'A' = paušál)\n"
            "actual = skutečné doložené výdaje\n\n"
            "Paušální sazby:\n"
            "  80% – zemědělská výroba, lesní a vodní hospodářství, řemeslné živnosti\n"
            "  60% – ostatní živnosti (§7 odst. 1 písm. b)\n"
            "  40% – jiné SVC (§7 odst. 1 písm. c, d)\n"
            "  30% – pronájem majetku ve SVC\n\n"
            "Caps pro rok 2024: 1 600 000 / 1 200 000 / 800 000 / 600 000 Kč."
        ),
        allowed_values="flat | actual",
        thresholds={
            "80%_cap": "1 600 000 Kč",
            "60%_cap": "1 200 000 Kč",
            "40%_cap": "800 000 Kč",
            "30%_cap": "600 000 Kč",
        },
        common_errors=[
            "Překročení stropu paušálních výdajů (automaticky ořízne engine)",
            "Přepnutí mezi metodami v průběhu roku (nelze)",
        ],
        source_document="§7 ZDP; pokyny k vyplnění Přílohy č. 1 DAP",
    ),

    "self_employment.nace_code": FieldDoc(
        title_cz="Kód NACE hlavní činnosti",
        title_en="NACE activity code",
        xml_element="VetaT",
        xml_attribute="c_nace",
        law_section="Nařízení (ES) č. 1893/2006; živnostenský zákon",
        description=(
            "Kód CZ-NACE (Statistical Classification of Economic Activities) "
            "hlavní vykonávané činnosti. Přebírá se z živnostenského listu "
            "nebo z registrace u FÚ."
        ),
        allowed_values="Alfanumerický kód dle číselníku CZ-NACE",
        common_errors=["Vložení starého OKEČ kódu místo NACE"],
        source_document="Živnostenský list / registrace OSVČ",
    ),

    # ---- capital_income -----------------------------------------------------

    "capital_income.items[].income_czk": FieldDoc(
        title_cz="Příjem z kapitálového majetku (§8)",
        title_en="Capital income amount",
        xml_element="VetaO",
        xml_attribute="kc_zakldan8",
        law_section="§8 zákona č. 586/1992 Sb.",
        description=(
            "Hrubý příjem z kapitálového majetku v Kč (bez odpočtu zahraničních daní). "
            "Zahrnuje: úroky z P2P půjček, dividendy ze zahraničí nezahrnuté do §36, "
            "podíly ze zisku zahraničních společností apod. "
            "Záhraniční příjmy se přepočítávají kursem ČNB."
        ),
        allowed_values="nezáporné celé číslo (Kč)",
        thresholds={},
        common_errors=[
            "Odvod čisté částky po zahraniční srážce místo hrubé",
            "Záměna §8 (kapitálové) za §10 (ostatní) příjmy",
        ],
        source_document="Výpisy z platforem (Twino, Mintos apod.)",
    ),

    "capital_income.items[].foreign_tax_czk": FieldDoc(
        title_cz="Zahraniční daň z kapitálových příjmů",
        title_en="Foreign tax withheld on capital income",
        xml_element="VetaW",
        xml_attribute="uhrn_uzndan",
        law_section="§38f zákona č. 586/1992 Sb.",
        description=(
            "Výše daně zaplacené v zahraničí v Kč (přepočtena kursem ČNB). "
            "Uplatňuje se jako zápočet daně (metoda prostého zápočtu). "
            "Zápočet je omezen stropem = (zahraniční příjem / celkový ZD) × česká daň."
        ),
        allowed_values="nezáporné celé číslo (Kč)",
        common_errors=[
            "Přímé odečtení zahraniční daně od příjmů místo zápočtu",
            "Překročení stropu zápočtu dle §38f odst. 2",
        ],
        source_document="Potvrzení zahraniční platformy / depozitáře",
    ),

    # ---- other_income -------------------------------------------------------

    "other_income.items[].income_czk": FieldDoc(
        title_cz="Ostatní příjmy (§10) – hrubé",
        title_en="Other income (§10) – gross",
        xml_element="VetaJ",
        xml_attribute="prijmy10",
        law_section="§10 zákona č. 586/1992 Sb.",
        description=(
            "Hrubé příjmy zahrnované do §10 (ostatní příjmy): prodej cenných papírů, "
            "prodej kryptoměn, příjmy z P2P půjček zařazené jako §10, "
            "příjmy z příležitostných činností, smluvní pokuty apod. "
            "Uvádějí se příjmy PŘED odečtením výdajů."
        ),
        allowed_values="nezáporné celé číslo (Kč)",
        common_errors=["Vložení čisté částky (po výdajích)"],
        source_document="Výpisy z brokerů, platforem, vlastní evidence",
    ),

    "other_income.items[].expenses_czk": FieldDoc(
        title_cz="Výdaje k ostatním příjmům (§10)",
        title_en="Expenses related to §10 income",
        xml_element="VetaJ",
        xml_attribute="vydaje10",
        law_section="§10 odst. 5 zákona č. 586/1992 Sb.",
        description=(
            "Výdaje prokazatelně vynaložené na dosažení §10 příjmů. "
            "Pro cenné papíry = pořizovací cena (nabývací hodnota). "
            "Výdaje nesmí přesáhnout příjmy z dané skupiny (§10 odst. 6). "
            "Záporný rozdíl = 0 (ztrátu nelze uplatnit ani převést)."
        ),
        allowed_values="nezáporné celé číslo (Kč)",
        thresholds={},
        common_errors=[
            "Chybějící doklad pořizovací ceny → celé příjmy zdaněny",
            "Zahrnutí výdajů jiné skupiny §10",
        ],
        source_document="Nákupní výpisy z brokerů (DEGIRO, IBKR apod.)",
    ),

    "other_income.items[].type_code": FieldDoc(
        title_cz="Kód druhu příjmu §10",
        title_en="§10 income type code",
        xml_element="VetaJ",
        xml_attribute="kod_dr_prij10",
        law_section="§10 zákona č. 586/1992 Sb.",
        description=(
            "Kódové označení druhu ostatního příjmu:\n"
            "D = příjmy z převodu cenných papírů a kryptoměn\n"
            "F = ostatní příjmy (§10 odst. 1 písm. a–f, h)\n\n"
            "Kryptoměny VŽDY kód D – časový test 3 let se NA NĚ nevztahuje."
        ),
        allowed_values="D | F",
        common_errors=[
            "Zařazení kryptoměn jako F (nesprávná skupina)",
            "Uplatnění časového testu u kryptoměn",
        ],
        source_document="Pokyny k vyplnění Přílohy č. 2 DAP",
    ),

    # ---- loss_carryover -----------------------------------------------------

    "loss_carryover.apply_this_year": FieldDoc(
        title_cz="Ztráta uplatňovaná v tomto roce (§34)",
        title_en="Loss carryover applied this year",
        xml_element="VetaO",
        xml_attribute="kc_ztrata2",
        law_section="§34 odst. 1 zákona č. 586/1992 Sb.",
        description=(
            "Výše pravomocně stanovené daňové ztráty z minulých let, "
            "uplatňovaná jako odčitatelná položka v tomto zdaňovacím období. "
            "Lze uplatnit za 5 bezprostředně předcházejících zdaňovacích období. "
            "Omezení: ztrátu lze odečíst POUZE od základu daně ze §7, §8, §9, §10 "
            "(nikoliv od §6). Maximálně do výše součtu těchto dílčích základů daně."
        ),
        allowed_values="nezáporné celé číslo (Kč) ≤ součet ZD §7+§8+§9+§10",
        thresholds={"2024": "max 5 let zpět (2019–2023)"},
        common_errors=[
            "Uplatnění ztráty vyšší než způsobilý základ daně",
            "Pokus o odpočet ze §6 základu daně",
            "Překročení 5leté lhůty pro uplatnění",
        ],
        source_document="Pravomocný platební výměr / daňové přiznání za rok vzniku ztráty",
    ),

    # ---- deductions ---------------------------------------------------------

    "deductions.pension.total_contributions": FieldDoc(
        title_cz="Celkové příspěvky na penzijní spoření",
        title_en="Total pension contributions paid",
        xml_element="VetaS",
        xml_attribute="kc_op15_12",
        law_section="§15 odst. 5 zákona č. 586/1992 Sb.",
        description=(
            "Celková výše příspěvků zaplacených v roce na penzijní připojištění se "
            "státním příspěvkem (III. pilíř) nebo doplňkové penzijní spoření (DPS). "
            "Odečíst lze pouze příspěvky převyšující měsíční práh:\n"
            "  2024: 1 000 Kč/měs → roční práh 12 000 Kč\n"
            "  2025: 1 700 Kč/měs → roční práh 20 400 Kč\n"
            "Roční strop odčitatelné částky:\n"
            "  2024: 24 000 Kč\n"
            "  2025: 48 000 Kč"
        ),
        allowed_values="nezáporné celé číslo (Kč)",
        thresholds={
            "2024_threshold": "12 000 Kč/rok",
            "2024_cap": "24 000 Kč",
            "2025_threshold": "20 400 Kč/rok",
            "2025_cap": "48 000 Kč",
        },
        common_errors=[
            "Zahrnutí příspěvků zaměstnavatele (ty se neodečítají poplatníkem)",
            "Neuvedení certified override z potvrzení penzijní společnosti",
        ],
        source_document="Potvrzení penzijní společnosti o příspěvcích za rok",
    ),

    "deductions.pension.override_deductible": FieldDoc(
        title_cz="Odpočitatelná částka dle potvrzení penzijní společnosti",
        title_en="Pension deductible override (provider-certified figure)",
        xml_element="VetaS",
        xml_attribute="kc_op15_12",
        law_section="§15 odst. 5 zákona č. 586/1992 Sb.",
        description=(
            "Pokud penzijní společnost ve svém potvrzení uvede konkrétní "
            "odpočitatelnou částku (ne celkové příspěvky), vyplňte ji sem. "
            "Engine pak tuto hodnotu použije přímo (s kontrolou stropu) "
            "místo vlastního výpočtu z total_contributions."
        ),
        allowed_values="nezáporné celé číslo (Kč) nebo null",
        thresholds={"2024_cap": "24 000 Kč", "2025_cap": "48 000 Kč"},
        common_errors=["Překopírování celkových příspěvků místo odpočitatelné části"],
        source_document="Potvrzení penzijní společnosti – řádek 'odčitatelná částka'",
    ),

    "deductions.mortgage_interest.interest_paid": FieldDoc(
        title_cz="Zaplacené úroky z hypotéky",
        title_en="Mortgage interest paid",
        xml_element="VetaS",
        xml_attribute="kc_op28_5",
        law_section="§15 odst. 3 zákona č. 586/1992 Sb.",
        description=(
            "Výše úroků z hypotečního úvěru nebo úvěru ze stavebního spoření "
            "zaplacených v průběhu zdaňovacího období. Odečíst lze úroky:\n"
            "  úvěr sjednaný před 2021: max. 300 000 Kč/rok\n"
            "  úvěr sjednaný 2021 a pozdě: max. 150 000 Kč/rok\n"
            "Úvěr musí financovat bydlení na území ČR nebo EU/EHP."
        ),
        allowed_values="nezáporné celé číslo (Kč)",
        thresholds={
            "pre_2021_cap": "300 000 Kč",
            "2021_plus_cap": "150 000 Kč",
        },
        common_errors=[
            "Zahrnutí jistiny (jen úroky jsou odpočitatelné)",
            "Použití špatného stropu dle roku sjednání úvěru",
        ],
        source_document="Potvrzení banky / stavební spořitelny o zaplacených úrocích",
    ),

    "deductions.mortgage_interest.loan_year": FieldDoc(
        title_cz="Rok sjednání hypotečního úvěru",
        title_en="Mortgage origination year",
        xml_element="VetaS",
        xml_attribute="m_uroky",
        law_section="§15 odst. 3 zákona č. 586/1992 Sb.",
        description=(
            "Rok, ve kterém byl hypoteční úvěr sjednán (uzavřena smlouva). "
            "Určuje platný strop odpočtu úroků:\n"
            "  < 2021 → 300 000 Kč\n"
            "  ≥ 2021 → 150 000 Kč"
        ),
        allowed_values="celé číslo (rok), např. 2019 nebo 2022",
        common_errors=["Vložení roku refinancování místo původního sjednání"],
        source_document="Smlouva o hypotečním úvěru",
    ),

    # ---- children -----------------------------------------------------------

    "children[].birth_number": FieldDoc(
        title_cz="Rodné číslo dítěte",
        title_en="Child birth number (rodné číslo)",
        xml_element="VetaA",
        xml_attribute="vyzdite_r_cislo",
        law_section="§35c zákona č. 586/1992 Sb.",
        description=(
            "Rodné číslo vyživovaného dítěte bez lomítka (10 číslic). "
            "EPO provádí kritické kontroly: RČ musí být platné a odlišné "
            "od RČ poplatníka."
        ),
        allowed_values="10-ciferný řetězec bez lomítka",
        common_errors=[
            "Zahrnutí lomítka",
            "RČ dítěte shodné s RČ poplatníka",
            "Neplatné RČ (neodpovídá modulo 11)",
        ],
        source_document="Rodný list dítěte",
    ),

    "children[].months_1st_child": FieldDoc(
        title_cz="Počet měsíců jako 1. dítě",
        title_en="Months qualifying as 1st child",
        xml_element="VetaA",
        xml_attribute="vyzdite_pocmes",
        law_section="§35c zákona č. 586/1992 Sb.",
        description=(
            "Počet kalendářních měsíců, ve kterých bylo dítě vyživováno "
            "a kvalifikovalo se jako 1. dítě v rodině. "
            "Roční sleva 2024: 15 204 Kč (1 267 Kč/měs). "
            "Pořadí dítěte (1., 2., 3.+) závisí na celkovém počtu vyživovaných "
            "dětí v domácnosti, nikoli na věku."
        ),
        allowed_values="0–12",
        thresholds={"2024_annual": "15 204 Kč", "2024_monthly": "1 267 Kč"},
        common_errors=[
            "Záměna pořadí dítěte (1./2./3.)",
            "Zahrnutí měsíců, ve kterých dítě nesplňovalo podmínky",
        ],
        source_document="Vlastní evidence / rodný list / potvrzení školy",
    ),

    "children[].months_2nd_child": FieldDoc(
        title_cz="Počet měsíců jako 2. dítě",
        title_en="Months qualifying as 2nd child",
        xml_element="VetaA",
        xml_attribute="vyzdite_pocmes2",
        law_section="§35c zákona č. 586/1992 Sb.",
        description=(
            "Roční sleva 2024: 22 320 Kč (1 860 Kč/měs). "
            "Viz months_1st_child pro obecný popis."
        ),
        allowed_values="0–12",
        thresholds={"2024_annual": "22 320 Kč", "2024_monthly": "1 860 Kč"},
        common_errors=["Záměna pořadí dítěte"],
        source_document="Vlastní evidence / rodný list",
    ),

    "children[].months_3rd_child": FieldDoc(
        title_cz="Počet měsíců jako 3.+ dítě",
        title_en="Months qualifying as 3rd+ child",
        xml_element="VetaA",
        xml_attribute="vyzdite_pocmes3",
        law_section="§35c zákona č. 586/1992 Sb.",
        description=(
            "Roční sleva 2024: 27 840 Kč (2 320 Kč/měs). "
            "Viz months_1st_child pro obecný popis."
        ),
        allowed_values="0–12",
        thresholds={"2024_annual": "27 840 Kč", "2024_monthly": "2 320 Kč"},
        common_errors=["Záměna pořadí dítěte"],
        source_document="Vlastní evidence / rodný list",
    ),

    # ---- bank_account -------------------------------------------------------

    "bank_account.account_number": FieldDoc(
        title_cz="Číslo bankovního účtu (bez kódu banky)",
        title_en="Bank account number (without bank code)",
        xml_element="VetaN",
        xml_attribute="zvp_c_komds",
        law_section="§155 zákon č. 280/2009 Sb.",
        description=(
            "Číslo účtu ve formátu PŘEDČÍSLÍ-ZÁKLADNÍSČÍSLO bez kódu banky. "
            "Slouží pro vrácení přeplatku na dani (zp_vrac='U')."
        ),
        allowed_values="řetězec, formát dle banky",
        common_errors=["Zahrnutí kódu banky do čísla účtu"],
        source_document="Bankovní výpis / internet banking",
    ),

    "bank_account.bank_code": FieldDoc(
        title_cz="Kód banky",
        title_en="Bank code",
        xml_element="VetaN",
        xml_attribute="zvp_k_bank",
        law_section="§155 zákon č. 280/2009 Sb.",
        description=(
            "Čtyřciferný kód banky dle číselníku ČNB. "
            "Např. 0800 = Česká spořitelna, 2010 = Fio banka, 0300 = ČSOB."
        ),
        allowed_values="4-ciferný kód banky dle číselníku ČNB",
        common_errors=["Vložení BIC/SWIFT místo kódu banky"],
        source_document="Bankovní výpis / číselník ČNB bank",
    ),
}


# ---------------------------------------------------------------------------
# Printers
# ---------------------------------------------------------------------------

def print_all_fields() -> None:
    """Print a rich table of all registered YAML field paths and their metadata."""
    table = Table(
        title="DPFDP7 YAML Field Documentation",
        show_header=True,
        show_lines=True,
    )
    table.add_column("YAML path", style="cyan", no_wrap=True, min_width=35)
    table.add_column("Title (CZ)", style="green", min_width=25)
    table.add_column("XML elem/attr", style="yellow", no_wrap=True)
    table.add_column("Law §", style="magenta", min_width=20)
    table.add_column("Source document", style="white")

    for path, doc in sorted(FIELD_DOCS.items()):
        table.add_row(
            path,
            doc.title_cz,
            f"{doc.xml_element}/@{doc.xml_attribute}",
            doc.law_section,
            doc.source_document,
        )

    console.print(table)


def print_field(path: str) -> None:
    """Print detailed documentation for a single YAML field path.

    Args:
        path: Dot-separated YAML path, e.g. 'deductions.pension.total_contributions'.
    """
    doc = FIELD_DOCS.get(path)
    if doc is None:
        console.print(f"[red]Field '{path}' not found.[/red]")
        console.print("Available paths:")
        for p in sorted(FIELD_DOCS.keys()):
            console.print(f"  {p}")
        return

    console.print(f"\n[bold cyan]{path}[/bold cyan]")
    console.print(f"[bold]Title (CZ):[/bold] {doc.title_cz}")
    console.print(f"[bold]Title (EN):[/bold] {doc.title_en}")
    console.print(f"[bold]XML:[/bold] [yellow]{doc.xml_element}[/yellow] / [yellow]@{doc.xml_attribute}[/yellow]")
    console.print(f"[bold]Law:[/bold] {doc.law_section}")
    console.print(f"[bold]Allowed values:[/bold] {doc.allowed_values}")
    console.print()
    console.print("[bold]Description:[/bold]")
    console.print(doc.description)

    if doc.thresholds:
        console.print()
        console.print("[bold]Thresholds:[/bold]")
        for year, val in doc.thresholds.items():
            console.print(f"  {year}: {val}")

    if doc.common_errors:
        console.print()
        console.print("[bold]Common errors:[/bold]")
        for err in doc.common_errors:
            console.print(f"  [red]•[/red] {err}")

    if doc.source_document:
        console.print()
        console.print(f"[bold]Source document:[/bold] {doc.source_document}")
    console.print()
