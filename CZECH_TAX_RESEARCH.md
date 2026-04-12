# Czech Tax System Research - Formats, Automation & Electronic Filing

## Table of Contents
1. [Official Government Portals](#official-government-portals)
2. [Tax Filing XML Formats](#tax-filing-xml-formats)
3. [ISDOC - Electronic Invoice Standard](#isdoc---electronic-invoice-standard)
4. [Data Mailbox (Datová schránka)](#data-mailbox-datová-schránka)
5. [Social Security (ČSSZ) Electronic Submissions](#social-security-čssz-electronic-submissions)
6. [VAT Control Statement (Kontrolní hlášení)](#vat-control-statement-kontrolní-hlášení)
7. [Exchange Rate APIs (ČNB)](#exchange-rate-apis-čnb)
8. [Open Source Tools & Libraries](#open-source-tools--libraries)
9. [Upcoming Changes (2026)](#upcoming-changes-2026)

---

## Official Government Portals

### Primary Portals
| Portal | URL | Purpose |
|--------|-----|---------|
| Finanční správa | https://financnisprava.gov.cz | Main Czech Financial Administration |
| MOJE daně | https://www.mojedane.cz | Tax portal for e-filing |
| EPO Application | https://adisspr.mfcr.cz | Electronic submissions application |
| ČSSZ ePortal | https://eportal.cssz.cz | Social security administration |
| portal.gov.cz | https://portal.gov.cz | General government services portal |

### Key Documentation URLs
- **XML Structure Specifications**: https://adisspr.mfcr.cz/dpr/adis/idpr_pub/epo2_info/popis_struktury_seznam.faces
- **EPO Documentation**: https://adisspr.mfcr.cz/pmd/dokumentace/popis-struktur-epo

---

## Tax Filing XML Formats

### Governing Directive
**Pokyn GFŘ-D-50** (effective July 1, 2021) establishes the format and structure of data messages for electronic tax submissions. It replaced previous directives D-349 → GFŘ-D-24 → GFŘ-D-48.

### Document Type Codes

#### VAT (DPH) Forms
| Code | Description | XSD URL |
|------|-------------|---------|
| DPHDP3 | VAT Return (Přiznání k DPH) | https://adisspr.mfcr.cz/adis/jepo/schema/dphdp3_epo2.xsd |
| DPHKH1 | VAT Control Statement | https://adisspr.mfcr.cz/adis/jepo/schema/dphkh1_epo2.xsd |
| DPHSHV | VIES Summary Statement | Available on Tax Portal |
| DPHEVD | VAT Evidence Statement | Available on Tax Portal |
| DPHOC1 | CESOP Notification | Available on Tax Portal |
| DPHZVD | VAT Refund Request | Available on Tax Portal |
| DPHREF | VAT Refund Access Request | Available on Tax Portal |

#### Personal Income Tax (DPFDP)
| Code | Description | Period |
|------|-------------|--------|
| DPFDP7 | Personal Income Tax Return | 2024+ |
| DPFDP6 | Personal Income Tax Return | 2021-2023 |
| DPFZC2 | Dependent Activity Returns | 2024+ |
| DPFZC1 | Dependent Activity Returns | Older |

#### Corporate Income Tax (DPPDP)
| Code | Description | Period |
|------|-------------|--------|
| DPPDP9 | Corporate Tax Return | 2021-2026 |
| DPPDP8 | Corporate Tax Return | 2015-2020 |
| DPPDP7 | Corporate Tax Return | Older |

### DPHDP3 (VAT Return) XML Structure

```xml
<Pisemnost>  <!-- Root element -->
  <VetaD>    <!-- Declaration Header -->
    rok="YYYY"           <!-- Calendar year (required) -->
    mesic="1-12"         <!-- Month for monthly filers -->
    ctvrt="1-4"          <!-- Quarter for quarterly filers -->
    dapdph_forma="B|O|D|E"  <!-- B=Standard, O=Corrective, D=Supplementary -->
    typ_platce="P|I|S|N|R|D"  <!-- Taxpayer type -->
  </VetaD>

  <VetaP>    <!-- Taxpayer Information (mandatory) -->
    dic="..."            <!-- Tax ID (1-10 digits) -->
    c_ufo="..."          <!-- Financial office code (3 digits) -->
    typ_ds="F|P"         <!-- F=Natural person, P=Legal entity -->
    <!-- Contact details, representative info -->
  </VetaP>

  <Veta1>    <!-- Output Tax - Sales -->
    obrat23="..."        <!-- Standard rate supplies -->
    obrat5="..."         <!-- Reduced rate supplies -->
    dan_pzb23="..."      <!-- Intra-community acquisitions -->
    <!-- etc. -->
  </Veta1>

  <Veta2>    <!-- Supplies Outside Tuzemsko -->
    pln_vyvoz="..."      <!-- Export value -->
    dod_zb="..."         <!-- EU deliveries -->
  </Veta2>

  <Veta3>    <!-- Additional Supplies -->
  </Veta3>

  <Veta4>    <!-- Input Tax - Purchases -->
    odp_tuz23="..."      <!-- Domestic purchases deduction -->
  </Veta4>
</Pisemnost>
```

**Data Types:**
- All monetary values: `xs:decimal` with `totalDigits="14"` and `fractionDigits="0"`
- Date format: `DD.MM.YYYY` pattern

---

## ISDOC - Electronic Invoice Standard

### Overview
ISDOC (Information System Document) is the Czech national standard for electronic invoicing in XML format. Current version: **6.0.2** (though 6.0.1 is more widely supported).

### Legal Basis
- Compliant with EU Directive 2014/55/EU
- Accepted alongside UBL 2.1 and EDIFACT for cross-border transactions
- Mandatory for B2G (Business-to-Government) transactions

### Key Features
- Embeds invoice data in readable XML format
- Can be embedded in PDF (ISDOC.PDF format)
- Supports electronic signatures for authenticity

### Schema Resources
- **Official site**: https://isdoc.cz
- **Schema documentation**: https://isdoc.cz/6.0/doc-en/isdoc-invoice-6_0_1_xsd.html
- **GitHub organization**: https://github.com/isdoc

### ISDOC Invoice Structure (Key Elements)

```xml
<Invoice version="6.0.1">
  <DocumentType>1-7</DocumentType>  <!-- Invoice type code -->
  <ID>...</ID>                       <!-- Invoice number -->
  <UUID>...</UUID>                   <!-- Unique identifier -->
  <IssueDate>YYYY-MM-DD</IssueDate>
  <TaxPointDate>...</TaxPointDate>
  <VATApplicable>true|false</VATApplicable>
  <LocalCurrencyCode>CZK</LocalCurrencyCode>

  <AccountingSupplierParty>
    <Party>
      <PartyIdentification><ID>...</ID></PartyIdentification>  <!-- IČO -->
      <PartyName><Name>...</Name></PartyName>
      <PostalAddress>...</PostalAddress>
      <PartyTaxScheme><CompanyID>...</CompanyID></PartyTaxScheme>  <!-- DIČ -->
    </Party>
  </AccountingSupplierParty>

  <AccountingCustomerParty>...</AccountingCustomerParty>

  <InvoiceLines>
    <InvoiceLine>
      <ID>1</ID>
      <InvoicedQuantity unitCode="PCE">1</InvoicedQuantity>
      <LineExtensionAmount>...</LineExtensionAmount>
      <UnitPrice>...</UnitPrice>
      <ClassifiedTaxCategory>
        <Percent>21</Percent>
        <VATApplicable>true</VATApplicable>
      </ClassifiedTaxCategory>
      <Item><Description>...</Description></Item>
    </InvoiceLine>
  </InvoiceLines>

  <TaxTotal>...</TaxTotal>
  <LegalMonetaryTotal>
    <TaxExclusiveAmount>...</TaxExclusiveAmount>
    <TaxInclusiveAmount>...</TaxInclusiveAmount>
    <PayableAmount>...</PayableAmount>
  </LegalMonetaryTotal>

  <PaymentMeans>
    <Payment>
      <Details>
        <BankAccount>
          <ID>...</ID>           <!-- Account number -->
          <BankCode>...</BankCode>
          <IBAN>...</IBAN>
        </BankAccount>
        <VariableSymbol>...</VariableSymbol>
      </Details>
    </Payment>
  </PaymentMeans>
</Invoice>
```

### Document Types
| Code | Type |
|------|------|
| 1 | Invoice (Faktura) |
| 2 | Credit Note (Dobropis) |
| 3 | Debit Note (Vrubopis) |
| 4 | Proforma Invoice |
| 5 | Advance Invoice |
| 6 | Credit Note for Advance |
| 7 | Simplified Tax Document |

---

## Data Mailbox (Datová schránka)

### Overview
Datová schránka is a secure electronic mailbox for official communication with Czech government. Messages have legal validity equivalent to registered mail.

### Key Facts
- Mandatory for all legal entities and entrepreneurs since January 1, 2023
- Messages considered received after 10 days, even if unopened
- Free to set up and use for individuals

### Submission Requirements
When submitting tax forms via data mailbox:
- Must be in published XML format (per Pokyn GFŘ-D-50)
- PDF format is NOT accepted for electronic submissions
- Can use EPO application to generate compliant XML

### API Integration
**PHP Library**: [dfridrich/CzechDataBox](https://github.com/dfridrich/CzechDataBox)

Features:
- Login with username/password or certificate
- List sent/received messages
- Download signed messages
- Get message attachments

```php
// Example usage
$dataBox = new CzechDataBox($username, $password);
$messages = $dataBox->getReceivedMessages();
```

### Data Box IDs for Tax Submissions
- ČSSZ e-podání: `5ffu6xk` (for ELDP submissions)

---

## Social Security (ČSSZ) Electronic Submissions

### Submission Methods
1. **VREP/APEP** - Public interface requiring recognized electronic signature
2. **Data mailbox** - To locally competent OSSZ/PSSZ/MSSZ
3. **ČSSZ ePortal** - Direct web submission with verified identity

### Required Forms (XML Format)
| Form | Description |
|------|-------------|
| ELDP | Evidenční list důchodového pojištění |
| ONZ | Oznámení o nástupu do zaměstnání |
| PVPOJ | Přehled o výši pojistného |
| NEMPRI | Nemocenské příspěvky |

### VREP/APEP Technical Requirements
- XML format complying with ČSSZ XSD schemas
- Recognized electronic signature (certificate must be pre-registered at OSSZ)
- SSL certificates published at: cssz.cz → Služby pro vás → e-Podání → Ke stažení

### Resources
- **ePortal**: https://eportal.cssz.cz
- **Technical documentation**: https://www.cssz.cz/zpusoby-elektronickeho-podani-pro-zamestnavatele

---

## VAT Control Statement (Kontrolní hlášení)

### Overview
Introduced January 1, 2016 as anti-fraud measure. Reports detailed transaction data.

### Submission Requirements
- **Electronic only** - no paper submissions accepted
- **Deadline**: 25th day of month following the period
- **Format**: XML (DPHKH1) via EPO or data mailbox
- If sending from third-party software, must be ZIP compressed

### XML Structure (DPHKH1)
File naming: `DPHKH1-<IČO>-<datum>-<čas>-pracovni.xml`

Sections:
- **Header** - Basic identification
- **Payer** - Company information
- **A.1-A.5** - Completed transactions (sales)
- **B.1-B.3** - Received transactions (purchases)

### XSD Schema
https://adisspr.mfcr.cz/adis/jepo/schema/dphkh1_epo2.xsd

### Documentation
- https://financnisprava.gov.cz/cs/dane/dane/dan-z-pridane-hodnoty/kontrolni-hlaseni-dph/struktura-pro-podani-kontrolniho-hlaseni-xml

---

## Exchange Rate APIs (ČNB)

### Czech National Bank Exchange Rates

#### XML Endpoint
```
https://www.cnb.cz/cs/financni_trhy/devizovy_trh/kurzy_devizoveho_trhu/denni_kurz.xml
```

Optional parameter: `?date=DD.MM.YYYY`

#### TXT Endpoint
```
https://www.cnb.cz/cs/financni_trhy/devizovy_trh/kurzy_devizoveho_trhu/denni_kurz.txt
```

#### Swagger API Documentation
https://api.cnb.cz/cnbapi/swagger-ui.html

### Usage Notes
- If date parameter is missing/invalid, returns current rate
- If no rate exists for given day (weekend/holiday), returns nearest newer rate
- UTF-8 encoding

### Libraries
- **Python**: [tkarabela/okane](https://github.com/tkarabela/okane) - camt.053 bank statement parser
- **C#/.NET**: [GitHub Gist](https://gist.github.com/ridercz/66f22ce86d082f059d26cde05ac69f87) - CNB rate processor

---

## Open Source Tools & Libraries

### ISDOC (Electronic Invoicing)

| Language | Library | URL |
|----------|---------|-----|
| Node.js | node-isdoc | https://github.com/deltazero-cz/node-isdoc |
| PHP | adawolfa/isdoc | https://packagist.org/packages/adawolfa/isdoc |
| - | isdoc.pdf | https://github.com/isdoc/isdoc.pdf |

**node-isdoc features:**
- Parse, modify, create ISDOC invoices
- Validate against XSD schema

**PHP adawolfa/isdoc:**
- Auto-generated from official XSD schema
- Parse and generate ISDOC files

### Data Mailbox (Datová schránka)

| Language | Library | URL |
|----------|---------|-----|
| PHP | CzechDataBox | https://github.com/dfridrich/CzechDataBox |

### Tax Calculators

| Project | Description | URL |
|---------|-------------|-----|
| czech-tax-calculator | Stock/crypto tax calculations | https://github.com/marty-cz/czech-tax-calculator |

**Features:**
- Processes buys, sells, dividends, fees
- Supports ČNB exchange rates (daily and annual)
- Outputs Excel reports (not XML for submission)

### Bank Statement Parsing

| Language | Library | URL |
|----------|---------|-----|
| Python | okane | https://github.com/tkarabela/okane |

- Parses camt.053 XML format (Czech Banking Association dialect)

### Czech Open Data

- **GitHub organization**: https://github.com/datagov-cz (Czech government open data)

---

## Upcoming Changes (2026)

### JMHZ - Unified Monthly Employer Report

Starting 2026, employers must submit a single unified monthly report (JMHZ - Jednotné měsíční hlášení zaměstnavatele) replacing ~25 different forms.

#### Timeline
| Date | Milestone |
|------|-----------|
| January 1, 2026 | Start collecting new data |
| April 1, 2026 | Hybrid regime begins |
| April 2026 (due May 20) | First mandatory submission |
| June 30, 2026 | Retroactive reporting for Jan-Mar 2026 |
| July 1, 2026 | Strict employee registration before work starts |

#### Key Changes
- **Single submission** to ČSSZ replacing multiple forms to different agencies
- **Up to 400 data points** per employee
- **New identifiers**: OIČ + employment relationship identifier
- **ELDP obligation ends** for 2026+ (last ELDP for 2025 due in 2026)
- **All electronic** - paper submissions ending

#### Technical Requirements
- XML data messages via data mailbox
- API integration via VREP/APEP
- ČSSZ ePortal for smaller employers
- Free online form from Ministry of Labour for small businesses

#### Where to Find Specs
ČSSZ will publish detailed data structure specifications. Check:
- https://www.cssz.cz (Czech, English, German, French, Russian)

---

## EPO API - Third Party Interface (Official Documentation v1.10)

### Overview
The EPO (Elektronická podání) system **has official HTTP POST endpoints** for programmatic access. This is documented in "Obecný popis struktury souborů a rozhraní pro třetí strany společného technického zařízení správců daně (Podatelny EPO)" Version 1.10.

**Local copy:** `docs/PodatelnaEPO.pdf` (22 pages, 372 KB)

### HTTP POST Endpoints

| Endpoint | URL | Purpose |
|----------|-----|---------|
| Submission | `https://adisspr.mfcr.cz/dpr/epo_podani` | Submit tax filings |
| Status Check | `https://adisspr.mfcr.cz/dpr/epo_stav` | Check submission status |
| Receipt Retrieval | `https://adisspr.mfcr.cz/dpr/epo_prijeti` | Get offline processing confirmation |

### Test Mode (Validation Without Submission)

**YES, you can validate without submitting!**

Add `&test=1` parameter to validate your XML without actually filing:

```
POST https://adisspr.mfcr.cz/dpr/epo_podani?test=1
```

In test mode:
- System performs full validation (ZAREP signature, formal and content checks)
- Does NOT submit the filing to tax authority
- Returns XML error list of ALL discovered errors
- If no errors found, returns informational message:

```xml
<Chyby>
  <Chyba Typ="I" Zkr="TEST_REZIM">
    <Text>Podání nebylo přijato, protože bylo odesláno v testovacím režimu.</Text>
  </Chyba>
</Chyby>
```

**Note:** For large submissions ("rozsáhlé podání"), only structure validation is performed, not application controls.

### Request Parameters

**For Submission (`epo_podani`):**
```
POST /dpr/epo_podani?email=your@email.cz&test=1
Content-Type: application/octet-stream

[XML or PKCS#7 file content]
```

| Parameter | Required | Description |
|-----------|----------|-------------|
| `test` | No | Set to `1` for validation-only mode |
| `email` | No | Email for status change notifications |
| `otevriFormular` | No | Set to `1` to get URL for opening form in browser |

**For Status Check (`epo_stav`):**
```
POST /dpr/epo_stav
Content-Type: application/x-www-form-urlencoded

C=[submission_number]&H=[password]
```

| Parameter | Required | Description |
|-----------|----------|-------------|
| `C` | Yes | Submission number (Číslo podání) |
| `H` | Yes | System-generated password (Heslo) |

**For Receipt Retrieval (`epo_prijeti`):**
```
POST /dpr/epo_prijeti
Content-Type: application/x-www-form-urlencoded

C=[ID_predani]&H=[password]
```

### Status Response Elements

| Element | Description | Values |
|---------|-------------|--------|
| `por_podani` | Submission number | number |
| `apl_oblpod` | Application area | 3 chars (DSL, DNE, etc.) |
| `typ_podani` | Submission type | 3 chars (DAP, PIS, etc.) |
| `c_ufo_prij` | Target tax office number | 1-499 |
| `d_podani` | Submission date | date |
| `cas_podani` | Submission time | time |
| `p_zareppod` | ZAREP signature flag | A=with, N=without |
| `p_platnostpod` | Signature validity | A=valid, N=invalid, C=errors, K=pending |
| `p_chybapod` | Data error flag | N=none, S=structure, K=critical, I=info |
| `stav_podpre` | MF processing state | 0-5 |
| `stav_podapl` | Tax office state | 1-3 (1=pending, 2=rejected, 3=accepted) |

### Response Formats

**Successful Submission:**
- PKCS#7 signed confirmation (signed by tax authority certificate)
- Contains original submission in `<Data>` element (hex-encoded)
- Key response attributes in `Pisemnost/Podani/`:
  - `@Cislo` - Submission reference number (per §73 Tax Code)
  - `@Datum` - Date and time (XML standard format)
  - `@Heslo` - Password for status inquiries
  - `@ZAREP` - Boolean: qualified e-signature present
  - `@KC` - Control checksum (legacy)
  - `@sha` - SHA checksum of original file

**Offline Submission Confirmation:**
```xml
<Odpoved>
  <Potvrzeni ID_predani="..." Heslo="..."/>
</Odpoved>
```

**Validation Errors:**
```xml
<Chyby>
  <Chyba Typ="K" Zkr="ERROR_CODE" Radek="5" Polozka="dic" Oddil="P">
    <Text>Error description</Text>
  </Chyba>
</Chyby>
```

Error types (`Typ` attribute):
| Code | Czech | English | Effect |
|------|-------|---------|--------|
| I | Informativní | Informational | Info only |
| S | Chyba struktury | Structure error | Blocks submission |
| K | Kritická | Critical | Blocks submission |
| N | Propustná závažná | Severe passable | Allows submission, triggers review |
| P | Propustná | Passable | Minor, submission allowed |
| E | Výjimka Java | Java exception | System error |

### Authentication Requirements

**For actual submissions (not test mode):**
- Requires **ZAREP** (recognized electronic signature)
- PKCS#7 version 1.5 (RFC 2315), DER format (ITU-T X.690)
- Must be type "signedData"
- Must contain signed data (no external reference)
- Must include signer's certificate (embedded)
- Must contain exactly ONE signature
- Certificate from qualified trust service provider:
  - První certifikační autorita, a.s.
  - Česká pošta, s.p.
  - eIdentity a.s.
  - Other EU eIDAS providers (must meet I.CA QVerify requirements)

**For test/validation mode:** Can send unsigned XML directly.

### XML File Structure

```xml
<?xml version="1.0" encoding="UTF-8"?>
<Pisemnost nazevSW="Your App Name" verzeSW="1.0">
  <DPHDP3 verzePis="03.01">
    <VetaD rok="2024" mesic="12" ... />
    <VetaP dic="12345678" c_ufo="389" ... />
    <Veta1 obrat23="100000" ... />
    <!-- More VetaX elements -->
    <Prilohy>
      <ObecnaPriloha cislo="1" nazev="Attachment"
                     jm_souboru="file.pdf" kodovani="base64">
        [base64 encoded content]
      </ObecnaPriloha>
    </Prilohy>
  </DPHDP3>
</Pisemnost>
```

**Key structure rules:**
- Root element: `<Pisemnost>`
- Document type element (e.g., `<DPHDP3>`, `<DPFDP7>`) with `verzePis` attribute
- Records as `<VetaX .../>` where X = record type (D, P, 1, 2, etc.)
- Fields as XML attributes on VetaX elements
- Attachments in `<Prilohy>` container
- Attachment content base64 encoded
- Maximum file size limit (excluding attachments): varies by form type

### Encoding Requirements

Supported encodings (must declare in XML header if not UTF-8):
- WINDOWS-1250 (Czech)
- UTF-8 (recommended)
- UTF-16
- UNICODE
- US-ASCII
- ISO-8859-1, ISO-8859-2, ISO-8859-3 through ISO-8859-9
- EBCDIC-CP-US, EBCDIC-CP-CA, EBCDIC-CP-NL
- ISO-Latin-1, ISO-Latin-2

```xml
<?xml version="1.0" encoding="WINDOWS-1250"?>
```

### Content-Type Headers

| Purpose | Content-Type |
|---------|--------------|
| Unsigned XML | `application/octet-stream` |
| Signed PKCS#7 | `application/pkcs7-signature` |
| Signed PKCS#7 (alt) | `application/x-pkcs7-signature` |
| Form parameters | `application/x-www-form-urlencoded` |

### Example: Validate XML via cURL

```bash
# Validate VAT return XML without submitting (unsigned, test mode)
curl -X POST \
  "https://adisspr.mfcr.cz/dpr/epo_podani?test=1&email=you@example.com" \
  -H "Content-Type: application/octet-stream" \
  --data-binary @dphdp3_vat_return.xml
```

### Example: Get URL to Open in Browser Form

```bash
# Upload XML and get URL to edit in EPO web form
curl -X POST \
  "https://adisspr.mfcr.cz/dpr/epo_podani?otevriFormular=1" \
  -H "Content-Type: application/octet-stream" \
  --data-binary @my_submission.xml

# Response:
# <?xml version="1.0" encoding="UTF-8"?>
# <Url>https://adisspr.mfcr.cz/dpr/...</Url>
```

The returned URL is valid for 30 minutes and opens the EPO form with your data pre-loaded.

### Example: Check Submission Status

```bash
curl -X POST \
  "https://adisspr.mfcr.cz/dpr/epo_stav" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "C=123456789&H=generated_password"
```

### Local XSD Validation

Before hitting the API, validate locally against XSD schemas:

```bash
# Download XSD schema
wget https://adisspr.mfcr.cz/adis/jepo/schema/dphdp3_epo2.xsd

# Validate with xmllint
xmllint --schema dphdp3_epo2.xsd your_file.xml --noout

# Or with Python lxml
python3 -c "
from lxml import etree
schema = etree.XMLSchema(etree.parse('dphdp3_epo2.xsd'))
doc = etree.parse('your_file.xml')
print('Valid!' if schema.validate(doc) else schema.error_log)
"
```

### Documentation PDF

Full technical documentation (22 pages, Version 1.10):
- **Local copy**: `docs/PodatelnaEPO.pdf`
- **Online**: https://adisspr.mfcr.cz/dpr/adis/idpr_pub/epo2_info/PodatelnaEPO.pdf
- **Contents**:
  - File structure description
  - XML format rules
  - API endpoints and parameters
  - Test mode usage
  - Response schemas (Příloha 2, 3, 4)
  - Example XML file with attachment

---

## Summary of XSD Schema URLs

| Form Type | XSD URL |
|-----------|---------|
| VAT Return (DPHDP3) | https://adisspr.mfcr.cz/adis/jepo/schema/dphdp3_epo2.xsd |
| VAT Control Statement (DPHKH1) | https://adisspr.mfcr.cz/adis/jepo/schema/dphkh1_epo2.xsd |
| ISDOC Invoice 6.0.1 | https://isdoc.cz/6.0/isdoc-invoice-6.0.1.xsd |
| DAC7 | https://financnisprava.gov.cz/.../xsd-struktura-pro-tvorbu-xml-zprav-dac7 |

**Full list**: https://adisspr.mfcr.cz/dpr/adis/idpr_pub/epo2_info/popis_struktury_seznam.faces

---

## Sources

### Official Government
- [Finanční správa](https://financnisprava.gov.cz)
- [MOJE daně portal](https://www.mojedane.cz)
- [portal.gov.cz](https://portal.gov.cz)
- [ČSSZ](https://www.cssz.cz)
- [ČNB Exchange Rates](https://www.cnb.cz/en/financial-markets/foreign-exchange-market/central-bank-exchange-rate-fixing/)

### Schema Documentation
- [EPO XML Structures](https://adisspr.mfcr.cz/dpr/adis/idpr_pub/epo2_info/popis_struktury_seznam.faces)
- [ISDOC Schema](https://isdoc.cz/6.0/doc-en/isdoc-invoice-6_0_1_xsd.html)

### Open Source
- [ISDOC GitHub](https://github.com/isdoc)
- [node-isdoc](https://github.com/deltazero-cz/node-isdoc)
- [CzechDataBox](https://github.com/dfridrich/CzechDataBox)
- [czech-tax-calculator](https://github.com/marty-cz/czech-tax-calculator)

### News & Updates
- [JMHZ 2026 - ARROWS](https://arws.cz/news-at-arrows/jmhz-in-2026)
- [Deloitte - JMHZ](https://www.deloitte.com/cz-sk/en/services/tax/services/monthly-employer-report-jmhz.html)
- [EU eInvoicing - Czech Republic](https://ec.europa.eu/digital-building-blocks/sites/pages/viewpage.action?pageId=718735691)
