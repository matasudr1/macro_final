import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

EXCEL_PATH = "macroeconomics_data.xlsx"

df_france = pd.read_excel(EXCEL_PATH, sheet_name="task2_french")

print("="*80)
print("FRANCE DEBT SUSTAINABILITY DATA (2004-2024)")
print("="*80)
print(df_france.to_string(index=False))

fig, axes = plt.subplots(2, 2, figsize=(14, 10))
fig.suptitle("France: Debt Sustainability Indicators (2004-2024)", fontsize=14, fontweight='bold')

ax1 = axes[0, 0]
ax1.plot(df_france['Year'], df_france['EffectiveInterestRate'], 
         marker='o', linewidth=2, color='darkblue', markersize=4)
ax1.set_xlabel('Year')
ax1.set_ylabel('Effective Interest Rate (%)')
ax1.set_title('Effective Interest Rate (r_t)')
ax1.grid(True, alpha=0.3)
ax1.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

ax2 = axes[0, 1]
ax2.plot(df_france['Year'], df_france['Debt_to_GDP'], 
         marker='o', linewidth=2, color='darkred', markersize=4)
ax2.set_xlabel('Year')
ax2.set_ylabel('Debt-to-GDP Ratio (%)')
ax2.set_title('Debt-to-GDP Ratio (d_t)')
ax2.grid(True, alpha=0.3)

ax3 = axes[1, 0]
ax3.plot(df_france['Year'], df_france['PrimaryBalance'], 
         marker='o', linewidth=2, color='darkgreen', markersize=4)
ax3.set_xlabel('Year')
ax3.set_ylabel('Primary Balance (% of GDP)')
ax3.set_title('Primary Balance (pb_t)')
ax3.grid(True, alpha=0.3)
ax3.axhline(y=0, color='black', linestyle='-', linewidth=0.5)

ax4 = axes[1, 1]
ax4.plot(df_france['Year'], df_france['InterestPayments'], 
         marker='o', linewidth=2, color='purple', markersize=4)
ax4.set_xlabel('Year')
ax4.set_ylabel('Interest Payments (% of GDP)')
ax4.set_title('Interest Payments on Government Debt')
ax4.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("france_debt_indicators.png", dpi=150, bbox_inches='tight')
plt.close()

print("\n" + "="*80)
print("SUMMARY STATISTICS")
print("="*80)

summary_stats = pd.DataFrame({
    'Variable': ['Effective Interest Rate (%)', 'Debt-to-GDP (%)', 
                 'Primary Balance (% GDP)', 'Nominal GDP Growth (%)', 
                 'Interest Payments (% GDP)'],
    'Mean': [
        df_france['EffectiveInterestRate'].mean(),
        df_france['Debt_to_GDP'].mean(),
        df_france['PrimaryBalance'].mean(),
        df_france['NominalGDP_Growth'].mean(),
        df_france['InterestPayments'].mean()
    ],
    'Std Dev': [
        df_france['EffectiveInterestRate'].std(),
        df_france['Debt_to_GDP'].std(),
        df_france['PrimaryBalance'].std(),
        df_france['NominalGDP_Growth'].std(),
        df_france['InterestPayments'].std()
    ],
    'Min': [
        df_france['EffectiveInterestRate'].min(),
        df_france['Debt_to_GDP'].min(),
        df_france['PrimaryBalance'].min(),
        df_france['NominalGDP_Growth'].min(),
        df_france['InterestPayments'].min()
    ],
    'Max': [
        df_france['EffectiveInterestRate'].max(),
        df_france['Debt_to_GDP'].max(),
        df_france['PrimaryBalance'].max(),
        df_france['NominalGDP_Growth'].max(),
        df_france['InterestPayments'].max()
    ]
})

print(summary_stats.to_string(index=False))

print("\n" + "="*80)
print("KEY OBSERVATIONS")
print("="*80)

print(f"""
1. DEBT-TO-GDP TRAJECTORY:
   - Started at {df_france['Debt_to_GDP'].iloc[0]:.1f}% in {df_france['Year'].iloc[0]}
   - Reached {df_france['Debt_to_GDP'].max():.1f}% at peak (year {df_france.loc[df_france['Debt_to_GDP'].idxmax(), 'Year']:.0f})
   - Current level: {df_france['Debt_to_GDP'].iloc[-1]:.1f}% in {df_france['Year'].iloc[-1]:.0f}
   - Average over period: {df_france['Debt_to_GDP'].mean():.1f}%

2. EFFECTIVE INTEREST RATE:
   - Average: {df_france['EffectiveInterestRate'].mean():.2f}%
   - Range: {df_france['EffectiveInterestRate'].min():.2f}% to {df_france['EffectiveInterestRate'].max():.2f}%
   - Trend: {"Declining" if df_france['EffectiveInterestRate'].iloc[-1] < df_france['EffectiveInterestRate'].iloc[0] else "Increasing"}

3. PRIMARY BALANCE:
   - Average: {df_france['PrimaryBalance'].mean():.2f}% of GDP
   - Deficit years: {(df_france['PrimaryBalance'] < 0).sum()} out of {len(df_france)} years
   - Largest deficit: {df_france['PrimaryBalance'].min():.2f}% (year {df_france.loc[df_france['PrimaryBalance'].idxmin(), 'Year']:.0f})
   - Current: {df_france['PrimaryBalance'].iloc[-1]:.2f}% of GDP

4. GDP GROWTH vs INTEREST RATE:
   - Average nominal GDP growth: {df_france['NominalGDP_Growth'].mean():.2f}%
   - Average effective interest rate: {df_france['EffectiveInterestRate'].mean():.2f}%
   - Growth-Interest differential (g - r): {df_france['NominalGDP_Growth'].mean() - df_france['EffectiveInterestRate'].mean():.2f} pp
   - {"Favorable" if df_france['NominalGDP_Growth'].mean() > df_france['EffectiveInterestRate'].mean() else "Unfavorable"} for debt sustainability (on average)
""")

df_france.to_csv("france_debt_data.csv", index=False)

print("\n" + "="*80)
print("SECTION 2.2: 20-YEAR GROWTH BASELINE")
print("="*80)

g_20 = df_france['NominalGDP_Growth'].mean()

d_2024 = df_france.loc[df_france['Year'] == 2024, 'Debt_to_GDP'].values[0]
r_2024 = df_france.loc[df_france['Year'] == 2024, 'EffectiveInterestRate'].values[0]
pb_2024 = df_france.loc[df_france['Year'] == 2024, 'PrimaryBalance'].values[0]

print(f"Average nominal GDP growth (g_20): {g_20:.2f}%")
print(f"Debt-to-GDP (d_2024): {d_2024:.1f}%")
print(f"Effective interest rate (r_2024): {r_2024:.1f}%")
print(f"Primary balance (pb_2024): {pb_2024:.1f}% of GDP")

print(f"\nAssumptions: g={g_20:.2f}%, r={r_2024:.2f}%, pb={pb_2024:.2f}%")

years_projection = list(range(2025, 2035))
debt_projection = [d_2024]
r_projection = [r_2024]
pb_projection = [pb_2024]

r_future = r_2024
pb_future = pb_2024
g_future = g_20

for year in years_projection:
    d_prev = debt_projection[-1]
    d_new = ((1 + r_future/100) / (1 + g_future/100)) * d_prev - pb_future
    debt_projection.append(d_new)
    r_projection.append(r_future)
    pb_projection.append(pb_future)

debt_projection_values = debt_projection[1:]

df_projection = pd.DataFrame({
    'Year': years_projection,
    'Debt_to_GDP_Projected': debt_projection_values,
    'Interest_Rate': r_projection[1:],
    'Primary_Balance': pb_projection[1:],
    'GDP_Growth': [g_future] * len(years_projection)
})

print(f"\nProjected debt trajectory (2025-2034):")
print(df_projection.to_string(index=False))

delta_d = ((1 + r_future/100) / (1 + g_future/100)) * d_2024 - pb_future - d_2024

if abs(delta_d) < 0.1:
    stability = "STABLE (approximately constant)"
elif delta_d > 0:
    stability = "INCREASING (unsustainable path)"
else:
    stability = "DECREASING (improving)"

print(f"Debt trajectory: {stability} (Δd = {delta_d:.2f} pp/year)")

pb_stab = ((r_future - g_future) / (1 + g_future/100)) * d_2024 / 100

print(f"\n" + "-"*80)
print(f"STABILIZING PRIMARY BALANCE")
print(f"-"*80)
print(f"pb^stab = {pb_stab:.2f}% of GDP")
print(f"Current pb = {pb_2024:.2f}% of GDP")
print(f"Required adjustment: {pb_stab - pb_2024:.2f} pp")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

ax1.plot(df_france['Year'], df_france['Debt_to_GDP'], 
         marker='o', linewidth=2, color='darkred', label='Historical', markersize=4)
ax1.plot(df_projection['Year'], df_projection['Debt_to_GDP_Projected'], 
         marker='s', linewidth=2, linestyle='--', color='orange', label='Projected (g=g₂₀)', markersize=4)
ax1.axhline(y=d_2024, color='gray', linestyle=':', linewidth=1, label=f'2024 level ({d_2024:.1f}%)')
ax1.set_xlabel('Year')
ax1.set_ylabel('Debt-to-GDP Ratio (%)')
ax1.set_title('Debt Trajectory: Historical and Projected')
ax1.legend()
ax1.grid(True, alpha=0.3)

historical_changes = df_france['Debt_to_GDP'].diff()
ax2.plot(df_france['Year'], historical_changes, 
         marker='o', linewidth=2, color='darkblue', label='Historical Δd', markersize=4)
ax2.axhline(y=delta_d, color='orange', linestyle='--', linewidth=2, 
            label=f'Projected Δd = {delta_d:.2f} pp/year')
ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
ax2.set_xlabel('Year')
ax2.set_ylabel('Annual Change in Debt Ratio (pp)')
ax2.set_title('Annual Change in Debt-to-GDP Ratio')
ax2.legend()
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("france_debt_projection_g20.png", dpi=150, bbox_inches='tight')
plt.close()

df_projection.to_csv("france_debt_projection.csv", index=False)

print("\n" + "="*80)
print("SECTION 2.3: INTEREST-RATE THRESHOLD")
print("="*80)

pb_current = pb_2024
d_current = d_2024
g_current = g_20

r_threshold = g_current + (pb_current * (1 + g_current/100) / d_current) * 100

print(f"\n" + "-"*80)
print(f"THRESHOLD INTEREST RATE")
print(f"-"*80)
print(f"r^stab = {r_threshold:.2f}%")
print(f"Current r = {r_2024:.2f}%")
print(f"Difference: {r_2024 - r_threshold:.2f} pp")

pb_scenarios = [-5, -4, -3, -2, -1, 0, 1]
r_thresholds = []

print(f"\n" + "-"*80)
print(f"SENSITIVITY ANALYSIS")
print(f"-"*80)
print(f"{'Primary Balance (% GDP)':>25s} | {'Threshold Rate (%)':>20s}")
print(f"-"*80)

for pb_scenario in pb_scenarios:
    r_thresh_scenario = g_current + (pb_scenario * (1 + g_current/100) / d_current) * 100
    r_thresholds.append(r_thresh_scenario)
    marker = " <-- Current" if abs(pb_scenario - pb_current) < 0.1 else ""
    print(f"{pb_scenario:>25.1f} | {r_thresh_scenario:>20.2f}{marker}")

fig, ax = plt.subplots(figsize=(10, 6))

ax.plot(pb_scenarios, r_thresholds, marker='o', linewidth=2, color='darkgreen', markersize=8)
ax.axhline(y=r_2024, color='red', linestyle='--', linewidth=2, label=f'Current r = {r_2024:.2f}%')
ax.axvline(x=pb_current, color='blue', linestyle='--', linewidth=2, label=f'Current pb = {pb_current:.2f}%')
ax.scatter([pb_current], [r_threshold], color='red', s=200, zorder=5, 
           label=f'Current position (pb={pb_current:.2f}%, r^stab={r_threshold:.2f}%)')

ax.set_xlabel('Primary Balance (% of GDP)', fontsize=12)
ax.set_ylabel('Threshold Interest Rate (%)', fontsize=12)
ax.set_title('Interest Rate Threshold for Debt Stability\n(at current debt level and growth rate)', fontsize=13)
ax.legend(loc='best')
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("france_interest_rate_threshold.png", dpi=150, bbox_inches='tight')
plt.close()

print("\n" + "="*80)
print("COMBINED SCENARIO CHART")
print("="*80)

debt_scenario1 = [d_2024]
for year in range(10):
    d_prev = debt_scenario1[-1]
    d_new = ((1 + r_2024/100) / (1 + g_20/100)) * d_prev - pb_2024
    debt_scenario1.append(d_new)

debt_scenario2 = [d_2024]
for year in range(10):
    d_prev = debt_scenario2[-1]
    d_new = ((1 + r_2024/100) / (1 + g_20/100)) * d_prev - pb_stab
    debt_scenario2.append(d_new)

projection_years = [2024] + list(range(2025, 2035))

fig, ax = plt.subplots(figsize=(12, 6))

ax.plot(projection_years, debt_scenario1, marker='o', linewidth=2.5, 
        color='red', label=f'Scenario 1: Current deficit (pb={pb_2024:.2f}%)', markersize=6)
ax.plot(projection_years, debt_scenario2, marker='s', linewidth=2.5, 
        color='green', label=f'Scenario 2: Stabilizing deficit (pb={pb_stab:.2f}%)', markersize=6)
ax.axhline(y=d_2024, color='gray', linestyle=':', linewidth=1.5, alpha=0.7)

ax.set_xlabel('Year', fontsize=12)
ax.set_ylabel('Debt-to-GDP Ratio (%)', fontsize=12)
ax.set_title(f'France Debt Projections: Current vs Stabilizing Deficit\n(g={g_20:.2f}%, r={r_2024:.2f}%)', 
             fontsize=13, fontweight='bold')
ax.legend(loc='best', fontsize=11)
ax.grid(True, alpha=0.3)

ax.annotate(f'2024: {d_2024:.1f}%', 
            xy=(2024, d_2024), xytext=(2024, d_2024-5),
            fontsize=10, ha='center')
ax.annotate(f'2034: {debt_scenario1[-1]:.1f}%', 
            xy=(2034, debt_scenario1[-1]), xytext=(2034, debt_scenario1[-1]+3),
            fontsize=10, ha='center', color='red')
ax.annotate(f'2034: {debt_scenario2[-1]:.1f}%', 
            xy=(2034, debt_scenario2[-1]), xytext=(2034, debt_scenario2[-1]-3),
            fontsize=10, ha='center', color='green')

plt.tight_layout()
plt.savefig("france_debt_scenarios_comparison.png", dpi=150, bbox_inches='tight')
plt.close()

