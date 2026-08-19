# Smart Financial Allocation & Risk Engine (SalaryStrat)

An open-source, Python-powered financial planning engine and interactive educational framework. **SFARE** helps individuals and families intelligently optimize their salary allocation across mandatory expenses, tax-advantaged accounts, lifestyle spending, and active investment strategies.

Through dynamic multi-year forecasting and statistical Monte Carlo trading simulations, SFARE equips users with quantitative insights into long-term compound growth versus the statistical reality of day trading risks.

---

## 🎯 Project Goals

The main objectives of this project are:
1. **Holistic Household Financial Planning:** Provide a unified platform that ingests multi-salary household incomes, applies realistic tax and bonus estimates, and automates optimal dollar routing across various investment/expense buckets.
2. **Quantitative Risk Education:** Educate users on the explicit risks of day trading using Monte Carlo simulations and probability modeling rather than anecdotal rules of thumb.
3. **Automated Tax Cascade:** Maximally leverage tax-sheltered accounts (**401(k)**, **IRA**, **HSA**) before routing funds into discretionary taxable accounts or trading allocations.
4. **Customizable Lifestyle Balance:** Integrate a *Lifestyle Adjustment Metric* that balances long-term wealth accumulation with real-world entertainment, fun, and immediate quality of life.

---

## ✨ Key Features

### 1. Family & Multi-Salary Aggregation
- Input and merge multiple salary streams (e.g., dual-earner households).
- Calculate estimated base pay vs. variable annual performance bonuses.
- Custom tax assumptions and filing status settings.

### 2. Salary Breakdown & Optimization Cascade
- **Mandatory Expense Layer:** Deducts essential recurring obligations (bills, rent/mortgage, insurance premiums).
- **Lifestyle Metric:** Sets aside a user-defined percentage or fixed dollar amount for entertainment, travel, and personal enjoyment.
- **Tax-Advantaged Cascade:** Automatically routes remaining funds based on optimal efficiency:
  1. Employer 401(k) Match (Instant 100% ROI)
  2. Health Savings Account (HSA) (Triple tax advantage)
  3. Roth / Traditional Individual Retirement Accounts (IRAs)
  4. Maxing out remaining 401(k) contribution limit
  5. Taxable Brokerage / Risk Capital

### 3. Day Trading Educational & Risk Engine
- Dedicated educational module focused on position sizing, leverage risks, and capital loss probabilities.
- Explains the mathematical friction of short-term capital gains tax vs. long-term passive holding.
- Visualizes drawdowns, win-rate sensitivity, and account ruin probability.

### 4. Monte Carlo Trading Simulations
- Simulates thousands of potential trade trajectories based on historical volatility, win rates, and risk-reward ratios.
- Generates probability distribution curves (e.g., 5th, 50th, and 95th percentiles) for active trading accounts over custom time horizons.

### 5. X-Year Cash Flow & Compound Interest Forecasting
- Multi-year forward forecasting (1 to 30+ years) showing cumulative portfolio value over time.
- Adjusts for inflation, salary growth rates, and dynamic contribution increases.
- Displays full cash flow breakdowns per account type year-by-year.

---

## 📌 Scope Boundaries

| In Scope | Out of Scope (Future Roadmap) |
| :--- | :--- |
| Single & dual-income salary parsing | Direct portfolio-to-portfolio benchmark comparisons |
| Tax-advantaged cascade optimization | Real-time brokerage API trading execution |
| Fixed expenses & lifestyle budget allocation | Tax return filing & automated tax filing integrations |
| Monte Carlo active risk simulations | Direct bank account linking (Plaid integration) |
| Multi-year cumulative cash flow & compound returns | |

---

## 🏗 System Architecture & Workflow

[ Dual/Single Salary Input ] ──> [ Estimated Bonus Parser ]
                                              │
                                              ▼
                                 [ Net Income Deductions ]
                                 ├── Fixed Bills & Insurance
                                 └── Lifestyle Adjuster (Fun/Misc)
                                              │
                                              ▼
                                 [ Tax-Advantaged Cascade ]
                                 ├── 1. 401(k) Employer Match
                                 ├── 2. Max HSA Contribution
                                 ├── 3. Max Roth/Traditional IRA
                                 └── 4. Max Remaining 401(k) Limit
                                              │
                                              ▼
                                 [ Surplus Discretionary Capital ]
                                 ├── Passive Index Funds / Taxable
                                 └── Day Trading Risk Allocation
                                              │
                                              ▼
                                 [ Monte Carlo Risk Simulation ]
                                              │
                                              ▼
                                 [ X-Year Compound Forecast ]
