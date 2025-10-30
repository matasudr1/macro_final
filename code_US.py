import pandas as pd
import numpy as np
import statsmodels.api as sm
import matplotlib.pyplot as plt

EXCEL_PATH = "macroeconomics_data.xlsx"

def load_series_qe(path, sheet_name, date_col, value_col, outname):
    """Load time series from Excel and convert to quarter-end timestamps."""
    df = pd.read_excel(path, sheet_name=sheet_name)
    df.columns = df.columns.astype(str).str.strip()

    if date_col not in df.columns:
        cand = [c for c in df.columns if c.strip().lower() == date_col.strip().lower()]
        if cand:
            date_col = cand[0]
        else:
            raise ValueError(f"Date column '{date_col}' not found in sheet '{sheet_name}'. "
                             f"Available: {list(df.columns)}")

    if value_col not in df.columns:
        cand = [c for c in df.columns if c.strip().lower() == value_col.strip().lower()]
        if cand:
            value_col = cand[0]
        else:
            if df.shape[1] >= 2:
                print(f"Warning: '{value_col}' not found in '{sheet_name}'. "
                      f"Using second column '{df.columns[1]}' instead.")
                value_col = df.columns[1]
            else:
                raise ValueError(f"Value column '{value_col}' not found in '{sheet_name}'.")

    dt = pd.to_datetime(df[date_col], errors="coerce")
    qe = dt.dt.to_period("Q").dt.to_timestamp(how="end")

    s = pd.Series(pd.to_numeric(df[value_col], errors="coerce").values, index=qe, name=outname)
    s = s.dropna().sort_index()
    return s

def load_forecast_qe(path, sheet_name, date_col, forecast_col, outname):
    """Load forecast data from Excel and convert to quarter-end timestamps."""
    df = pd.read_excel(path, sheet_name=sheet_name)
    df.columns = df.columns.astype(str).str.strip()
    
    if date_col not in df.columns:
        cand = [c for c in df.columns if c.strip().lower() == date_col.strip().lower()]
        if cand:
            date_col = cand[0]
        else:
            raise ValueError(f"Date column '{date_col}' not found in sheet '{sheet_name}'.")
    
    if forecast_col not in df.columns:
        cand = [c for c in df.columns if c.strip().lower() == forecast_col.strip().lower()]
        if cand:
            forecast_col = cand[0]
        else:
            raise ValueError(f"Forecast column '{forecast_col}' not found in sheet '{sheet_name}'.")
    
    dt = pd.to_datetime(df[date_col], errors="coerce")
    qe = dt.dt.to_period("Q").dt.to_timestamp(how="end")
    
    s = pd.Series(pd.to_numeric(df[forecast_col], errors="coerce").values, index=qe, name=outname)
    s = s.dropna().sort_index()
    return s


i = load_series_qe(EXCEL_PATH, "Federal_funds_rate_US_quarterly",
                   "observation_date", "BOGZ1FL072052006Q", "i")

pi = load_series_qe(EXCEL_PATH, "PCE_US_quarterly",
                    "observation_date", "DPCCRVIQ225SBEA", "pi")

pi_forecast = load_forecast_qe(EXCEL_PATH, "PCE_US_quarterly",
                               "observation_date", "Inflation_Forecast_1Y", "pi_forecast")

ygap = load_series_qe(EXCEL_PATH, "CBO_output_gap_quarterly",
                      "observation_date", "GDPC1_GDPPOT", "ygap")

data = pd.concat([i, pi, ygap], axis=1).dropna()
data = data.join(pi_forecast, how='left')

data = data.loc["1999-01-01":]

for col in ["i","pi","ygap"]:
    if data[col].abs().max() < 1:
        print(f"Warning: {col} looks like decimals; multiply by 100 if needed.")

PI_STAR = 2.0
data["pi_gap"] = data["pi"] - PI_STAR

X = sm.add_constant(data[["pi", "pi_gap", "ygap"]])
y = data["i"]
model = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4})

print("\n" + "="*80)
print("TAYLOR RULE WITH REALIZED INFLATION")
print("="*80)
print(model.summary())

const = model.params["const"]
phi_pi = model.params["pi_gap"]
phi_y  = model.params["ygap"]
coef_on_pi = model.params["pi"]
implied_r_star = const + phi_pi * PI_STAR

data["taylor93"] = (2 - 0.5*2) + 1.5*data["pi"] + 0.5*data["ygap"]
data["fitted"]   = model.fittedvalues
data["gap_OLS"]  = data["i"] - data["fitted"]
data["gap_T93"]  = data["i"] - data["taylor93"]


data_forecast = data[data["pi_forecast"].notna()].copy()
data_forecast["pi_forecast_gap"] = data_forecast["pi_forecast"] - PI_STAR

print("\n" + "="*80)
print("TAYLOR RULE WITH FORECASTED INFLATION")
print("="*80)

X_forecast = sm.add_constant(data_forecast[["pi_forecast", "pi_forecast_gap", "ygap"]])
y_forecast = data_forecast["i"]
model_forecast = sm.OLS(y_forecast, X_forecast).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
print(model_forecast.summary())

const_f = model_forecast.params["const"]
phi_pi_f = model_forecast.params["pi_forecast_gap"]
phi_y_f  = model_forecast.params["ygap"]
coef_on_pi_f = model_forecast.params["pi_forecast"]
implied_r_star_f = const_f + phi_pi_f * PI_STAR

data_forecast["fitted_forecast"] = model_forecast.fittedvalues
data_forecast["gap_forecast"] = data_forecast["i"] - data_forecast["fitted_forecast"]

data["fitted_forecast"] = np.nan
data.loc[data_forecast.index, "fitted_forecast"] = data_forecast["fitted_forecast"]

print("\n" + "="*80)
print("COMPARISON: REALIZED vs FORECASTED INFLATION")
print("="*80)

comparison = pd.DataFrame({
    "Model": ["Realized Inflation (Full Sample)", "Forecasted Inflation (Available Sample)"],
    "Sample Start": [data.index.min().date(), data_forecast.index.min().date()],
    "Sample End": [data.index.max().date(), data_forecast.index.max().date()],
    "N obs": [len(data), len(data_forecast)],
    "Constant": [const, const_f],
    "phi_pi (inflation gap coef)": [phi_pi, phi_pi_f],
    "phi_y (output gap coef)": [phi_y, phi_y_f],
    "Implied r*": [implied_r_star, implied_r_star_f],
    "R-squared": [model.rsquared, model_forecast.rsquared],
    "Mean Absolute Gap (pp)": [data["gap_OLS"].abs().mean(), data_forecast["gap_forecast"].abs().mean()]
})

print(comparison.to_string(index=False))
comparison.to_csv("US_forecast_comparison.csv", index=False)

data[["i","fitted","taylor93"]].plot(figsize=(10,5))
plt.title("US Policy Rate: Actual vs Estimated Taylor Rule")
plt.ylabel("Percent")
plt.xlabel("Date")
plt.tight_layout()
plt.show()


SUBPERIODS = [
    ("pre-GFC",      "1999-01-01", "2007-12-31"),
    ("post-GFC",     "2009-01-01", "2019-12-31"),
    ("COVID/energy", "2020-01-01", None),
]

rows = []
for label, start, end in SUBPERIODS:
    sub = data.loc[start:end]
    rows.append({
        "Subperiod": label,
        "Mean gap: Actual - OLS": sub["gap_OLS"].mean(),
        "Mean gap: Actual - Taylor93": sub["gap_T93"].mean(),
        "Std gap: Actual - OLS": sub["gap_OLS"].std(),
        "N (quarters)": len(sub)
    })

gap_tbl = pd.DataFrame(rows)

print("\n" + "="*80)
print("POLICY GAPS BY SUBPERIOD")
print("="*80)
print(gap_tbl.to_string(index=False))

gap_tbl.to_csv("US_policy_gap_table.csv", index=False)
data[["i","fitted","taylor93","gap_OLS","gap_T93"]].to_csv("US_taylor_rule_series.csv")

ax = data[["gap_OLS", "gap_T93"]].plot(figsize=(10,4))
ax.axhline(0, lw=1, color="black")
plt.title("US Policy Gaps (Actual minus Rule)")
plt.ylabel("pp"); plt.xlabel("Date")
plt.tight_layout()
plt.show()

us_gaps_bp = gap_tbl["Mean gap: Actual - Taylor93"] * 100
subperiod_labels = ['Pre-GFC\n(1999-2007)', 'Post-GFC\n(2009-2019)', 'COVID/Energy\n(2020-2024)']
fig, ax = plt.subplots(figsize=(8, 5))
bars = ax.bar(range(len(us_gaps_bp)), us_gaps_bp, color='green')
ax.set_xticks(range(len(us_gaps_bp)))
ax.set_xticklabels(subperiod_labels)
ax.set_ylabel("Policy Gap (basis points)")
ax.set_title("Average Policy Gaps: Actual Rate minus Taylor (1993) Rule (United States)")
for bar in bars:
    height = bar.get_height()
    ax.annotate(f"{height:+.0f}bp",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3 if height >= 0 else -10),
                textcoords="offset points",
                ha="center",
                va="bottom" if height >= 0 else "top")
plt.tight_layout()
plt.show()

fig, ax = plt.subplots(figsize=(12, 6))
ax.plot(data.index, data["i"], label="Actual Federal Funds Rate", color="black", linewidth=2)
ax.plot(data.index, data["fitted"], label="Fitted (Realized Inflation)", color="blue", linewidth=1.5, linestyle="--")
ax.plot(data.index, data["fitted_forecast"], label="Fitted (Forecasted Inflation)", color="red", linewidth=1.5, linestyle="-.")
ax.set_xlabel("Date")
ax.set_ylabel("Percent")
ax.set_title("US Taylor Rule: Comparison of Realized vs Forecasted Inflation")
ax.legend(loc="best")
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("US_taylor_rule_forecast_comparison.png", dpi=150)
plt.show()

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

ax1.plot(data.index, data["i"], label="Actual", color="black", linewidth=2)
ax1.plot(data.index, data["fitted"], label="Fitted (Realized π)", color="blue", linewidth=1.5, linestyle="--")
ax1.set_xlabel("Date")
ax1.set_ylabel("Percent")
ax1.set_title("Full Sample: Realized Inflation")
ax1.legend(loc="best")
ax1.grid(True, alpha=0.3)

ax2.plot(data_forecast.index, data_forecast["i"], label="Actual", color="black", linewidth=2)
ax2.plot(data_forecast.index, data_forecast["fitted_forecast"], label="Fitted (Forecasted π)", color="red", linewidth=1.5, linestyle="-.")
ax2.set_xlabel("Date")
ax2.set_ylabel("Percent")
ax2.set_title("Forecast Sample: Forecasted Inflation")
ax2.legend(loc="best")
ax2.grid(True, alpha=0.3)

plt.suptitle("US Taylor Rule: Realized vs Forecasted Inflation Approach", y=1.02, fontsize=14)
plt.tight_layout()
plt.savefig("US_taylor_rule_side_by_side.png", dpi=150)
plt.show()

data_export = data[["i", "pi", "pi_forecast", "ygap", "fitted", "fitted_forecast", "taylor93", "gap_OLS", "gap_T93"]].copy()
data_export.to_csv("US_taylor_rule_with_forecasts.csv")

