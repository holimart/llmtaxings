# OSVČ (Self-Employment) Taxation Rules

Guide for Czech self-employment income taxation under §7.

## What is OSVČ?

OSVČ (Osoba Samostatně Výdělečně Činná) = Self-Employed Person

Includes:
- Trade license holders (živnostníci)
- Freelancers
- Independent contractors
- Professionals (lawyers, doctors, consultants)
- Authors and artists

## Income Categories Under §7

### 7a - Agricultural Production
- Farming, forestry
- Flat-rate: 80% (max 1,600,000 CZK)

### 7b - Trade License (Živnost)
- Manufacturing, services, commerce
- Flat-rate: 60% (max 1,200,000 CZK)

### 7c - Other Business
- Professions not requiring license
- Flat-rate: 40% (max 800,000 CZK)

### 7d - Rental of Commercial Property
- Not residential (that's §9)
- Flat-rate: 30% (max 600,000 CZK)

## Expense Methods

### Flat-Rate Expenses (Paušální výdaje)

Simpler, no bookkeeping required:

| Activity | Rate | Maximum |
|----------|------|---------|
| Agriculture, crafts | 80% | 1,600,000 CZK |
| Trades (živnost) | 60% | 1,200,000 CZK |
| Other business | 40% | 800,000 CZK |
| Rental | 30% | 600,000 CZK |

**Advantages:**
- No need to track individual expenses
- Lower administrative burden
- Good for high-margin activities

**Disadvantages:**
- Cannot deduct actual expenses
- Cannot claim loss
- Must use for entire year

### Actual Expenses (Skutečné výdaje)

Track and deduct real business expenses:

**Deductible:**
- Office rent and utilities
- Equipment and supplies
- Professional services
- Travel costs
- Marketing and advertising
- Insurance
- Depreciation of assets
- Employee costs (if applicable)

**Not Deductible:**
- Personal expenses
- Fines and penalties
- Entertainment (limited)
- Commute to regular workplace

## Insurance Obligations

### Health Insurance (Zdravotní pojištění)

- Rate: 13.5% of profit (half of assessment base)
- Minimum: Based on minimum wage
- Paid monthly in advance
- Annual reconciliation by May 1

### Social Insurance (Sociální pojištění)

- Rate: 29.2% of profit (half of assessment base)
- Minimum: Based on average wage
- Paid monthly in advance
- Annual reconciliation with Přehled OSVČ

## VAT Registration

**Mandatory if:**
- Annual revenue > 2,000,000 CZK
- Intra-EU transactions above thresholds

**Optional registration:**
- May be beneficial if selling to VAT payers
- Can reclaim input VAT

## Flat-Rate Tax Regime (Paušální daň)

Special simplified regime for small OSVČ:

**Eligible if:**
- Annual income < 2,000,000 CZK
- Not VAT registered
- No employees

**Monthly payment (2024):**
- Approx. 7,500 CZK/month (covers tax + insurance)
- No annual tax return required
- No Přehled OSVČ required

## XML Reporting (DPFDP7 VetaC)

```xml
<VetaC
  p_pr7="A"                    <!-- Has §7 income -->
  pr7_typ="b"                  <!-- b=živnost, c=other, etc. -->
  pr7="1500000"                <!-- Gross revenue -->
  pr7_vyd="900000"             <!-- Expenses (60% flat or actual) -->
  pr7_pau="A"                  <!-- A=flat-rate, N=actual -->
  pr7_pau_pr="60"              <!-- Flat rate percentage -->
  pr7_zisk="600000"            <!-- Profit -->
  pr7_poj_soc="0"              <!-- Social ins. (separate reporting) -->
  pr7_poj_zdr="0"              <!-- Health ins. (separate reporting) -->
/>
```

## Calculation Example

**Scenario: IT Freelancer**

Revenue: 1,200,000 CZK
Method: Flat-rate 60%

```
Revenue:        1,200,000 CZK
Expenses (60%):   720,000 CZK
--------------------------
Profit (§7):      480,000 CZK

Tax base (with other deductions): ~450,000 CZK
Tax (15%): 67,500 CZK
Basic credit: -30,840 CZK
--------------------------
Tax due: 36,660 CZK
```

**Insurance:**
```
Assessment base: 480,000 × 50% = 240,000 CZK

Health (13.5%): 32,400 CZK annually
Social (29.2%): 70,080 CZK annually
```

## Monthly Advance Payments

### First Year
- No advances if new OSVČ
- Pay full amount with annual return

### Subsequent Years
Based on prior year's liability:

| Annual Tax | Monthly Advance |
|------------|-----------------|
| < 30,000 CZK | None |
| 30,000 - 150,000 CZK | 40% semi-annually |
| > 150,000 CZK | 25% quarterly |

## Required Records

Even with flat-rate expenses, maintain:
1. **Evidence of income** - invoices issued, bank statements
2. **Fixed assets register** - for depreciation tracking
3. **Employee records** - if applicable
4. **Mileage log** - if claiming vehicle expenses

## Common Business Expenses

### Home Office
- Proportional rent/mortgage interest
- Utilities (electricity, heating, internet)
- Based on % of home used for business

### Vehicle
- Actual expenses with mileage log, OR
- Flat rate: 5,000 CZK/month (or 4 CZK/km)
- Fuel, maintenance, insurance, depreciation

### Equipment
- Items < 80,000 CZK: full expense in year
- Items > 80,000 CZK: depreciate over useful life

### Professional Development
- Courses, certifications
- Books, subscriptions
- Conference attendance

## Combining OSVČ with Employment

If you're employed AND have OSVČ:
1. Report employment in VetaB (§6)
2. Report self-employment in VetaC (§7)
3. Pay insurance on combined income
4. May be main or secondary activity

**Secondary activity:**
- Already paying insurance through employment
- Lower minimum insurance bases
- Less administrative burden

## Annual Filings

### Income Tax (DPFDP7)
- Deadline: April 1 (paper), May 1 (electronic), July 1 (with advisor)
- File even if loss

### Přehled OSVČ (ČSSZ)
- Social insurance reconciliation
- Deadline: May 1 (or month after tax return)

### Přehled OSVČ (Health Insurance)
- Health insurance reconciliation
- Submit to your health insurance provider
- Same deadline as ČSSZ

### VAT Returns (if registered)
- Monthly or quarterly DPHDP3
- Monthly or quarterly DPHKH1
- Deadline: 25th of following month

## Checklist for OSVČ Tax Return

- [ ] Calculate total revenue
- [ ] Choose expense method (flat-rate vs actual)
- [ ] Calculate profit
- [ ] Gather insurance contribution records
- [ ] Apply deductions (mortgage, pension, etc.)
- [ ] Calculate tax and credits
- [ ] Verify insurance base calculations
- [ ] Prepare Přehled for ČSSZ
- [ ] Prepare Přehled for health insurance
- [ ] Submit DPFDP7 by deadline
