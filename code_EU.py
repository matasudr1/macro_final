import pandas as pd
import numpy as np
import statsmodels.api as sm
import matplotlib.pyplot as plt

EXCEL_PATH = "macroeconomics_data.xlsx"

def _resolve_sheet_name(path, sheet_hint):
    """Resolve Excel sheet name with flexible matching."""
    xls = pd.ExcelFile(path)
    sheets = xls.sheet_names
    norm = lambda s: ''.join(str(s).lower().strip().replace(' ', '').replace('_', '').replace('-', ''))
    target = norm(sheet_hint)

    for s in sheets:
        if norm(s) == target:
            return s
    for s in sheets:
        if target in norm(s):
            return s
    raise ValueError(f"Worksheet named '{sheet_hint}' not found. Available sheets: {sheets}")


def load_series_qe(path, sheet_name, date_col, value_col, outname):
    """Load time series from Excel and convert to quarter-end timestamps."""
    actual_sheet = _resolve_sheet_name(path, sheet_name)
    df = pd.read_excel(path, sheet_name=actual_sheet)
    df.columns = df.columns.astype(str).str.strip()

    if date_col not in df.columns:
        cand = [c for c in df.columns if c.strip().lower() == date_col.strip().lower()]
        if cand:
            date_col = cand[0]
        else:
            if df.shape[1] >= 2:
                print(f"Warning: Date column '{date_col}' not found in '{actual_sheet}'. "
                      f"Using first column '{df.columns[0]}' as dates.")
                date_col = df.columns[0]
            else:
                raise ValueError(f"Date column '{date_col}' not found in sheet '{actual_sheet}'. "
                                 f"Available: {list(df.columns)}")

    if value_col not in df.columns:
        cand = [c for c in df.columns if c.strip().lower() == value_col.strip().lower()]
        if cand:
            value_col = cand[0]
        else:
            if df.shape[1] >= 2:
                print(f"Warning: '{value_col}' not found in '{actual_sheet}'. "
                      f"Using second column '{df.columns[1]}' instead.")
                value_col = df.columns[1]
            else:
                raise ValueError(f"Value column '{value_col}' not found in '{sheet_name}'.")

    dt = pd.to_datetime(df[date_col], errors="coerce")
    qe = dt.dt.to_period("Q").dt.to_timestamp(how="end")
    if qe.isna().mean() > 0.5:
        raw = df[date_col].astype(str).str.upper()
        norm1 = raw.str.replace(r"[^0-9Q]", "", regex=True)
        q_lead = norm1.str.match(r"^Q[1-4][0-9]{4}$")
        norm2 = norm1.copy()
        norm2[q_lead] = norm1[q_lead].str.replace(r"^Q([1-4])([0-9]{4})$", r"\2Q\1", regex=True)
        good = norm2.str.match(r"^[0-9]{4}Q[1-4]$")
        qe_fb = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
        try:
            qe_fb.loc[good] = pd.PeriodIndex(norm2[good], freq="Q").to_timestamp(how="end").values
        except Exception:
            pass
        if qe_fb.notna().sum() > qe.notna().sum():
            print("Info: Using quarter-string fallback to parse dates")
            qe = qe_fb

    s = pd.Series(pd.to_numeric(df[value_col], errors="coerce").values, index=qe, name=outname)
    if s.index.has_duplicates:
        s = s.groupby(level=0).mean()
    s = s.dropna().sort_index()
    return s

def load_eu_forecast_qe(path, sheet_name, date_col, forecast_col, outname):
    """Load EU inflation forecast data with quarter string parsing."""
    actual_sheet = _resolve_sheet_name(path, sheet_name)
    df = pd.read_excel(path, sheet_name=actual_sheet)
    df.columns = df.columns.astype(str).str.strip()
    
    if date_col not in df.columns:
        cand = [c for c in df.columns if c.strip().lower() == date_col.strip().lower()]
        if cand:
            date_col = cand[0]
        else:
            raise ValueError(f"Date column '{date_col}' not found in '{actual_sheet}'.")
    
    if forecast_col not in df.columns:
        cand = [c for c in df.columns if c.strip().lower() == forecast_col.strip().lower()]
        if cand:
            forecast_col = cand[0]
        else:
            raise ValueError(f"Forecast column '{forecast_col}' not found in '{actual_sheet}'.")
    
    raw = df[date_col].astype(str).str.upper()
    norm1 = raw.str.replace(r"[^0-9Q]", "", regex=True)
    q_lead = norm1.str.match(r"^Q[1-4][0-9]{4}$")
    norm2 = norm1.copy()
    norm2[q_lead] = norm1[q_lead].str.replace(r"^Q([1-4])([0-9]{4})$", r"\2Q\1", regex=True)
    good = norm2.str.match(r"^[0-9]{4}Q[1-4]$")
    
    qe = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    try:
        qe.loc[good] = pd.PeriodIndex(norm2[good], freq="Q").to_timestamp(how="end").values
    except Exception as e:
        print(f"Warning: Could not parse some quarters: {e}")
    
    s = pd.Series(pd.to_numeric(df[forecast_col], errors="coerce").values, index=qe, name=outname)
    if s.index.has_duplicates:
        s = s.groupby(level=0).mean()
    s = s.dropna().sort_index()
    return s


i_ea = load_series_qe(EXCEL_PATH, "ECB_deposit_rate_quarterly",
                      "observation_date", "ECBDFR", "i")

hicp = load_series_qe(EXCEL_PATH, "HICP_Europe_quarterly",
                      "observation_date", "HICP", "hicp")

hicp_forecast = load_eu_forecast_qe(EXCEL_PATH, "HICP_Europe_quarterly",
                                     "Quarter", "Expected inflation", "hicp_forecast")

ygap_ea = load_series_qe(EXCEL_PATH, "Europe_output_gap_quarterly",
                         "observation_date", "AMECO_GAP", "ygap")

pi_ea = hicp.pct_change() * 100
pi_ea.name = "pi"
pi_ea = pi_ea.dropna()

data_ea = pd.concat([i_ea, pi_ea, ygap_ea], axis=1).dropna()
data_ea = data_ea.join(hicp_forecast, how='left')

for col in ["i","pi","ygap"]:
    if data_ea[col].abs().max() < 1:
        print(f"Warning: {col} looks like decimals; multiply by 100 if needed.")

PI_STAR = 2.0
data_ea["pi_gap"] = data_ea["pi"] - PI_STAR

X = sm.add_constant(data_ea[["pi", "pi_gap", "ygap"]])
y = data_ea["i"]
model_ea = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4})

print("\n" + "="*80)
print("TAYLOR RULE WITH REALIZED INFLATION (EURO AREA)")
print("="*80)
print(model_ea.summary())

const = model_ea.params["const"]
phi_pi = model_ea.params["pi_gap"]
phi_y  = model_ea.params["ygap"]
coef_on_pi = model_ea.params["pi"]
implied_r_star = const + phi_pi * PI_STAR

data_ea["taylor93"] = (2 - 0.5*2) + 1.5*data_ea["pi"] + 0.5*data_ea["ygap"]
data_ea["fitted"]   = model_ea.fittedvalues
data_ea["gap_OLS"]  = data_ea["i"] - data_ea["fitted"]
data_ea["gap_T93"]  = data_ea["i"] - data_ea["taylor93"]


data_ea_forecast = data_ea[data_ea["hicp_forecast"].notna()].copy()
data_ea_forecast["hicp_forecast_gap"] = data_ea_forecast["hicp_forecast"] - PI_STAR

print("\n" + "="*80)
print("TAYLOR RULE WITH FORECASTED INFLATION (EURO AREA)")
print("="*80)

X_forecast = sm.add_constant(data_ea_forecast[["hicp_forecast", "hicp_forecast_gap", "ygap"]])
y_forecast = data_ea_forecast["i"]
model_ea_forecast = sm.OLS(y_forecast, X_forecast).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
print(model_ea_forecast.summary())

const_f = model_ea_forecast.params["const"]
phi_pi_f = model_ea_forecast.params["hicp_forecast_gap"]
phi_y_f  = model_ea_forecast.params["ygap"]
coef_on_pi_f = model_ea_forecast.params["hicp_forecast"]
implied_r_star_f = const_f + phi_pi_f * PI_STAR

data_ea_forecast["fitted_forecast"] = model_ea_forecast.fittedvalues
data_ea_forecast["gap_forecast"] = data_ea_forecast["i"] - data_ea_forecast["fitted_forecast"]

data_ea["fitted_forecast"] = np.nan
data_ea.loc[data_ea_forecast.index, "fitted_forecast"] = data_ea_forecast["fitted_forecast"]

print("\n" + "="*80)
print("COMPARISON: REALIZED vs FORECASTED INFLATION (EURO AREA)")
print("="*80)

comparison_ea = pd.DataFrame({
    "Model": ["Realized Inflation (Full Sample)", "Forecasted Inflation (Available Sample)"],
    "Sample Start": [data_ea.index.min().date(), data_ea_forecast.index.min().date()],
    "Sample End": [data_ea.index.max().date(), data_ea_forecast.index.max().date()],
    "N obs": [len(data_ea), len(data_ea_forecast)],
    "Constant": [const, const_f],
    "phi_pi (inflation gap coef)": [phi_pi, phi_pi_f],
    "phi_y (output gap coef)": [phi_y, phi_y_f],
    "Implied r*": [implied_r_star, implied_r_star_f],
    "R-squared": [model_ea.rsquared, model_ea_forecast.rsquared],
    "Mean Absolute Gap (pp)": [data_ea["gap_OLS"].abs().mean(), data_ea_forecast["gap_forecast"].abs().mean()]
})

print(comparison_ea.to_string(index=False))
comparison_ea.to_csv("EU_forecast_comparison.csv", index=False)

data_ea[["i","fitted","taylor93"]].plot(figsize=(10,5))
plt.title("Euro Area Policy Rate: Actual vs Estimated Taylor Rule")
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
    sub = data_ea.loc[start:end]
    rows.append({
        "Subperiod": label,
        "Mean gap: Actual - OLS": sub["gap_OLS"].mean(),
        "Mean gap: Actual - Taylor93": sub["gap_T93"].mean(),
        "Std gap: Actual - OLS": sub["gap_OLS"].std(),
        "N (quarters)": len(sub)
    })

gap_tbl_ea = pd.DataFrame(rows)

print("\n" + "="*80)
print("POLICY GAPS BY SUBPERIOD (EURO AREA)")
print("="*80)
print(gap_tbl_ea.to_string(index=False))

gap_tbl_ea.to_csv("EU_policy_gap_table.csv", index=False)
data_ea[["i","fitted","taylor93","gap_OLS","gap_T93"]].to_csv("EU_taylor_rule_series.csv")

ax = data_ea[["gap_OLS", "gap_T93"]].plot(figsize=(10,4))
ax.axhline(0, lw=1, color="black")
plt.title("Euro Area Policy Gaps (Actual minus Rule)")
plt.ylabel("pp"); plt.xlabel("Date")
plt.tight_layout()
plt.show()


ea_gaps_bp = (gap_tbl_ea["Mean gap: Actual - Taylor93"] * 100).reset_index(drop=True)

def _label_with_years(label, start, end):
    try:
        start_y = pd.Timestamp(start).year if start is not None else data_ea.index.min().year
    except Exception:
        start_y = data_ea.index.min().year
    try:
        end_y = pd.Timestamp(end).year if end is not None else data_ea.index.max().year
    except Exception:
        end_y = data_ea.index.max().year
    return f"{label}\n({start_y}-{end_y})"

subperiod_labels = [
    _label_with_years(label, start, end) for (label, start, end) in SUBPERIODS
]

if len(subperiod_labels) != len(ea_gaps_bp):
    subperiod_labels = list(gap_tbl_ea["Subperiod"].astype(str))

fig, ax = plt.subplots(figsize=(8, 5))
xs = np.arange(len(ea_gaps_bp))
bars = ax.bar(xs, ea_gaps_bp.values, color='tab:blue')
ax.set_xticks(xs)
ax.set_xticklabels(subperiod_labels)
ax.set_ylabel("Policy Gap (basis points)")
ax.set_title("Average Policy Gaps: Actual Rate minus Taylor (1993) Rule (Euro Area)")

for bar in bars:
    height = bar.get_height()
    ax.annotate(
        f"{height:+.0f}bp",
        xy=(bar.get_x() + bar.get_width() / 2, height),
        xytext=(0, 3 if height >= 0 else -10),
        textcoords="offset points",
        ha="center",
        va="bottom" if height >= 0 else "top",
    )

plt.tight_layout()

out_path = "EU_policy_gaps_bar.png"
fig.savefig(out_path, dpi=200)

plt.show()
plt.clf()

fig, ax = plt.subplots(figsize=(12, 6))
ax.plot(data_ea.index, data_ea["i"], label="Actual ECB Deposit Rate", color="black", linewidth=2)
ax.plot(data_ea.index, data_ea["fitted"], label="Fitted (Realized Inflation)", color="blue", linewidth=1.5, linestyle="--")
ax.plot(data_ea.index, data_ea["fitted_forecast"], label="Fitted (Forecasted Inflation)", color="red", linewidth=1.5, linestyle="-.")
ax.set_xlabel("Date")
ax.set_ylabel("Percent")
ax.set_title("Euro Area Taylor Rule: Comparison of Realized vs Forecasted Inflation")
ax.legend(loc="best")
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("EU_taylor_rule_forecast_comparison.png", dpi=150)
plt.show()

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

ax1.plot(data_ea.index, data_ea["i"], label="Actual", color="black", linewidth=2)
ax1.plot(data_ea.index, data_ea["fitted"], label="Fitted (Realized π)", color="blue", linewidth=1.5, linestyle="--")
ax1.set_xlabel("Date")
ax1.set_ylabel("Percent")
ax1.set_title("Full Sample: Realized Inflation")
ax1.legend(loc="best")
ax1.grid(True, alpha=0.3)

ax2.plot(data_ea_forecast.index, data_ea_forecast["i"], label="Actual", color="black", linewidth=2)
ax2.plot(data_ea_forecast.index, data_ea_forecast["fitted_forecast"], label="Fitted (Forecasted π)", color="red", linewidth=1.5, linestyle="-.")
ax2.set_xlabel("Date")
ax2.set_ylabel("Percent")
ax2.set_title("Forecast Sample: Forecasted Inflation")
ax2.legend(loc="best")
ax2.grid(True, alpha=0.3)

plt.suptitle("Euro Area Taylor Rule: Realized vs Forecasted Inflation Approach", y=1.02, fontsize=14)
plt.tight_layout()
plt.savefig("EU_taylor_rule_side_by_side.png", dpi=150)
plt.show()

data_ea_export = data_ea[["i", "pi", "hicp_forecast", "ygap", "fitted", "fitted_forecast", "taylor93", "gap_OLS", "gap_T93"]].copy()
data_ea_export.to_csv("EU_taylor_rule_with_forecasts.csv")
