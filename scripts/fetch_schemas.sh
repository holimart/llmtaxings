#!/usr/bin/env bash
# Fetch all XSD schemas from Czech tax portal

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCHEMA_DIR="${SCRIPT_DIR}/../schemas"

mkdir -p "$SCHEMA_DIR"

echo "Downloading XSD schemas to $SCHEMA_DIR..."

# Tax form schemas
SCHEMAS=(
    "dphdp3_epo2.xsd"   # VAT return
    "dphkh1_epo2.xsd"   # VAT control statement
    "dpfdp7_epo2.xsd"   # Personal income tax
    "dppdp9_epo2.xsd"   # Corporate income tax
    "dphdp4_epo2.xsd"   # VAT group return
    "dphshv_epo2.xsd"   # VIES summary
    "dphevd_epo2.xsd"   # VAT evidence
)

BASE_URL="https://adisspr.mfcr.cz/adis/jepo/schema"

for schema in "${SCHEMAS[@]}"; do
    target="$SCHEMA_DIR/$schema"
    if [[ -f "$target" ]]; then
        echo "  [skip] $schema (already exists)"
    else
        echo "  [fetch] $schema"
        curl -sS -o "$target" "$BASE_URL/$schema" || echo "  [warn] Failed to download $schema"
    fi
done

# ISDOC schema (optional)
ISDOC_URL="https://isdoc.cz/6.0/isdoc-invoice-6.0.1.xsd"
ISDOC_TARGET="$SCHEMA_DIR/isdoc-invoice-6.0.1.xsd"
if [[ ! -f "$ISDOC_TARGET" ]]; then
    echo "  [fetch] isdoc-invoice-6.0.1.xsd"
    curl -sS -o "$ISDOC_TARGET" "$ISDOC_URL" || echo "  [warn] Failed to download ISDOC schema"
else
    echo "  [skip] isdoc-invoice-6.0.1.xsd (already exists)"
fi

echo ""
echo "Schema download complete!"
echo "Schemas available in: $SCHEMA_DIR"
ls -la "$SCHEMA_DIR"/*.xsd 2>/dev/null | awk '{print "  " $NF}' || true
