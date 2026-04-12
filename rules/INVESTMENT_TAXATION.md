# Investment Taxation Rules - Czech Republic

Comprehensive guide for taxing investment income in Czech tax returns.

## Overview

Investment income falls primarily under **§8 (Capital Income)** of the Income Tax Act, with some items in **§10 (Other Income)**.

## Categories of Investment Income

### 1. Securities (Stocks, ETFs, Bonds)

#### Taxable Events
- Sale of securities held less than 3 years
- Annual sales exceeding 100,000 CZK (rule from 2025)

#### Tax-Exempt (Don't Report)
- Securities held more than 3 years
- Annual sales below 100,000 CZK (from 2025)
- Sales within tax-advantaged accounts (if available)

#### Cost Basis Methods
**FIFO (First In, First Out)** - Default and most common
```
Example:
  Buy 100 shares @ 100 CZK = 10,000 CZK
  Buy 50 shares @ 120 CZK = 6,000 CZK
  Sell 75 shares @ 150 CZK = 11,250 CZK

  Cost basis (FIFO): 75 × 100 = 7,500 CZK
  Profit: 11,250 - 7,500 = 3,750 CZK
```

**Weighted Average** - Alternative
```
  Total shares: 150
  Total cost: 16,000 CZK
  Avg cost: 106.67 CZK/share

  Sell 75: Cost = 75 × 106.67 = 8,000 CZK
  Profit: 11,250 - 8,000 = 3,250 CZK
```

#### Fees and Commissions
Include as part of cost basis:
- Brokerage commission on purchase (adds to cost)
- Brokerage commission on sale (reduces proceeds)
- Currency conversion fees (if applicable)

### 2. Dividends

#### Czech Dividends
- 15% withholding tax = **final tax**
- **Do not report** in tax return (already taxed)

#### Foreign Dividends
- **Report gross amount** in §8
- Credit foreign tax paid (max to Czech rate)
- Use ČNB rate on payment date

**Example - US Dividend:**
```
Gross dividend: $100
US withholding: $15 (15%)
Net received: $85

ČNB rate: 23.00 CZK/USD

Report in VetaD2:
  pr8 (income): $100 × 23.00 = 2,300 CZK

Credit in VetaPz:
  Foreign tax: $15 × 23.00 = 345 CZK
```

#### Qualified vs Non-Qualified
For tax treaty benefits, verify the dividend source country has a treaty with Czech Republic.

### 3. Interest Income

#### Bank Interest (Czech)
- Usually 15% withheld = final tax
- No reporting needed

#### P2P Lending Interest
- Taxable as §8 income
- Report gross, no withholding
- Include platform fees as expense

#### Foreign Bond Interest
- Report in §8
- Credit foreign tax if withheld

### 4. Cryptocurrency

**Important:** Crypto is taxed under **§10 (Other Income)**, not §8.

#### Taxable Events
- Sale for fiat currency
- Exchange for another crypto
- Payment for goods/services
- Mining rewards (when received)
- Staking rewards (when received)

#### Not Taxable
- Transfer between own wallets
- Holding (no tax until sold)

#### Cost Basis
Use **FIFO** method:
```
Buy 1 BTC @ 400,000 CZK
Buy 0.5 BTC @ 500,000 CZK
Sell 0.8 BTC @ 600,000 CZK

Cost basis: 0.8 × 400,000 = 320,000 CZK
Proceeds: 0.8 × 600,000 = 480,000 CZK
Taxable: 160,000 CZK
```

#### Time Test Exemption
**No time test for crypto** - always taxable regardless of holding period.

### 5. Options and Derivatives

- Gains taxed as §8 or §10 depending on nature
- Exercise of option: gains on underlying security rules
- Expired options: loss (may not be deductible)

### 6. Forex Trading

- Taxable as §8 (capital income) or §10
- Net gains are taxable
- Losses may offset gains within same category

## Currency Conversion Rules

### Single Transaction
Use ČNB rate on the **transaction date**:
- For purchase: date of buy order execution
- For sale: date of sell order execution
- For dividend: date of payment

### Annual Reporting Option
Can use **annual average ČNB rate** for simplicity.

### Example Calculation

```
January 15: Buy 100 AAPL @ $150
  ČNB rate: 22.50 CZK/USD
  Cost: $15,000 × 22.50 = 337,500 CZK

August 20: Sell 100 AAPL @ $180
  ČNB rate: 23.00 CZK/USD
  Proceeds: $18,000 × 23.00 = 414,000 CZK

Profit: 414,000 - 337,500 = 76,500 CZK
```

**Fetch rates:**
```bash
just exchange-rate --currency USD --date "15.01.2024"
just exchange-rate --currency USD --date "20.08.2024"
```

## Tax Rates

### Standard Rate
- **15%** on income up to 36× average wage (~1.5M CZK in 2024)
- **23%** on income above that threshold

### Effective Rate Example
```
Investment income: 200,000 CZK
Other income: 800,000 CZK (employment)
Total: 1,000,000 CZK

All at 15% = 150,000 CZK tax on investment portion
```

## Loss Handling

### Within Same Category
Losses can offset gains within the same income category in the same year.

### Capital Losses (§8)
```
Stock A gain: +50,000 CZK
Stock B loss: -20,000 CZK
Net §8 income: 30,000 CZK
```

### Loss Carryforward
**Limited:** Losses generally cannot be carried forward to future years for §8 income.

### Crypto Losses (§10)
Can offset other §10 gains in same year only.

## Broker Statement Processing

### Required Information
From broker statements, extract:
1. Trade date
2. Security identifier (ISIN, ticker)
3. Quantity bought/sold
4. Price per share
5. Total consideration
6. Currency
7. Fees/commissions

### Common Broker Formats

**Interactive Brokers:**
- Activity Statement → Trades section
- Currency: Account base currency
- Includes commission in separate column

**Degiro:**
- Transaction overview
- May need to combine buy/sell records

**Trading 212:**
- History export
- Includes FX rate used

### Aggregation for Tax Return

Sum all taxable transactions by category:
```
Total §8 proceeds: 500,000 CZK
Total §8 cost basis: 350,000 CZK
Net §8 income: 150,000 CZK
```

## Reporting in DPFDP7

### VetaD2 - Capital Income (§8)

```xml
<VetaD2
  p_pr8="A"
  pr8="500000"      <!-- Total proceeds -->
  pr8_vyd="350000"  <!-- Total cost basis -->
  pr8_zisk="150000" <!-- Net profit -->
/>
```

### VetaF - Other Income (§10) - for Crypto

```xml
<VetaF
  p_pr10="A"
  pr10="300000"     <!-- Crypto sale proceeds -->
  pr10_vyd="200000" <!-- Cost basis -->
  pr10_zisk="100000"<!-- Profit -->
/>
```

### VetaPz - Foreign Tax Credit

```xml
<VetaPz
  dan_zahr="5000"   <!-- Foreign tax paid -->
  zapocet="5000"    <!-- Credit claimed (max = CZ tax on that income) -->
/>
```

## Record Keeping Requirements

Maintain for **minimum 3 years** (recommended 10):
1. Trade confirmations
2. Broker statements
3. Exchange rate documentation
4. Cost basis calculations
5. Foreign tax withholding statements

## Common Mistakes to Avoid

1. **Forgetting currency conversion** - All amounts must be in CZK
2. **Wrong cost basis method** - Be consistent (FIFO recommended)
3. **Missing foreign dividends** - Even if tax withheld abroad
4. **Crypto as §8** - Should be §10
5. **Not claiming foreign tax credit** - Reduces double taxation
6. **Reporting exempt sales** - Don't include >3 year holdings

## Example: Full Investment Tax Calculation

**Scenario:**
- Sold stocks: +100,000 CZK profit (held 1 year)
- Foreign dividends: 30,000 CZK (5,000 CZK foreign tax)
- Crypto sale: +80,000 CZK profit

**Tax calculation:**
```
§8 Income (stocks + dividends): 100,000 + 30,000 = 130,000 CZK
§10 Income (crypto): 80,000 CZK

Total taxable: 210,000 CZK
Tax (15%): 31,500 CZK

Foreign tax credit: -5,000 CZK
Net tax: 26,500 CZK
```

**XML representation:**
```xml
<VetaD2 p_pr8="A" pr8="430000" pr8_vyd="300000" pr8_zisk="130000" />
<VetaF p_pr10="A" pr10="200000" pr10_vyd="120000" pr10_zisk="80000" />
<VetaPz dan_zahr="5000" zapocet="5000" />
```
