"""
Fama-French 3-Factor Model Solution
QF-Bench: fama-french-factor-model-new
"""

import json
import os
import math
import numpy as np
import pandas as pd
from scipy.stats import t as t_dist, f as f_dist
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# ─── Paths ─────────────────────────────────────────────────────────────────────
DATA_DIR   = os.environ.get('DATA_DIR',   '/app')
OUTPUT_DIR = os.environ.get('OUTPUT_DIR', '/app/output')
os.makedirs(OUTPUT_DIR, exist_ok=True)

SECTOR_MAP = {
    'IT':       ['AAPL', 'MSFT', 'GOOGL'],
    'Services': ['AMZN', 'MCD', 'UNH'],
    'Finance':  ['JPM', 'GS', 'V', 'BRK-B'],
}

# ─── Step 1: Load & Align Data ─────────────────────────────────────────────────
prices  = pd.read_csv(f'{DATA_DIR}/stock_prices.csv',    index_col='Date', parse_dates=True)
factors = pd.read_csv(f'{DATA_DIR}/ff3_factors_daily.csv', index_col='Date', parse_dates=True)

returns = prices.pct_change().iloc[1:]          # daily returns, drop first NaN row

common_idx = returns.index.intersection(factors.index)
returns = returns.loc[common_idx]
factors = factors.loc[common_idx]

n = len(common_idx)
assert n == 2515, f"Expected 2515 trading days, got {n}"

Mkt_RF = factors['Mkt-RF'].values
SMB    = factors['SMB'].values
HML    = factors['HML'].values
RF     = factors['RF'].values

tickers_sorted = sorted(returns.columns.tolist())

# ─── Step 2: OLS Regression helpers ────────────────────────────────────────────
X = np.column_stack([np.ones(n), Mkt_RF, SMB, HML])   # (n, 4)
k = 3  # number of factors

XtX     = X.T @ X
XtX_inv = np.linalg.inv(XtX)

# ─── Step 3: Newey-West optimal lag ────────────────────────────────────────────
L = math.floor(4 * (n / 100) ** (2 / 9))   # float division → 0.2222...
assert L == 8, f"Expected NW lag=8, got {L}"

# ─── Pre-build gamma sums for NW (vectorised per stock) ────────────────────────
def newey_west_cov(e, X, L):
    """Compute NW sandwich covariance for a single stock."""
    n = len(e)
    # S0: heteroskedasticity term
    eX = e[:, None] * X          # (n,4) elementwise broadcast
    S0 = eX.T @ eX               # (4,4) raw sum

    S = S0.copy()
    for j in range(1, L + 1):
        w = 1 - j / (L + 1)     # Bartlett weight (denominator = L+1)
        # Gamma_j: raw sum over t = j..n-1 (0-indexed)
        Gj = (e[j:, None] * X[j:]).T @ (e[:-j, None] * X[:-j])   # (4,4)
        S += w * (Gj + Gj.T)

    XtX_inv_local = np.linalg.inv(X.T @ X)
    V_NW = XtX_inv_local @ S @ XtX_inv_local
    return V_NW

# ─── Run regressions ────────────────────────────────────────────────────────────
results_stocks = {}
residuals_matrix = np.zeros((n, len(tickers_sorted)))   # for GRS
rolling_betas_dict = {}   # ticker → array of rolling mkt betas

for i_t, ticker in enumerate(tickers_sorted):
    y = returns[ticker].values - RF     # excess return

    beta, res, rank, sv = np.linalg.lstsq(X, y, rcond=None)
    alpha_d  = beta[0]
    beta_mkt = beta[1]
    beta_smb = beta[2]
    beta_hml = beta[3]

    yhat = X @ beta
    e    = y - yhat
    residuals_matrix[:, i_t] = e

    SS_res = np.dot(e, e)
    SS_tot = np.dot(y - y.mean(), y - y.mean())
    R2     = 1 - SS_res / SS_tot
    adj_R2 = 1 - (1 - R2) * (n - 1) / (n - k - 1)

    # OLS standard errors
    MSE   = SS_res / (n - k - 1)
    var_b = MSE * XtX_inv
    SE_ols = np.sqrt(np.diag(var_b))

    t_alpha     = alpha_d / SE_ols[0]
    df_resid    = n - k - 1
    p_alpha     = 2 * t_dist.sf(abs(t_alpha), df_resid)

    # Newey-West
    V_NW        = newey_west_cov(e, X, L)
    t_alpha_nw  = alpha_d / np.sqrt(V_NW[0, 0])
    p_alpha_nw  = 2 * t_dist.sf(abs(t_alpha_nw), df_resid)

    # Durbin-Watson
    DW = np.sum(np.diff(e) ** 2) / SS_res

    # Performance metrics
    alpha_ann       = alpha_d * 252
    ann_excess_ret  = np.mean(y) * 252
    info_ratio      = alpha_ann / (np.std(e, ddof=1) * np.sqrt(252))
    treynor         = ann_excess_ret / beta_mkt

    # Rolling 252-day betas
    win = 252
    roll_betas = []
    roll_dates = []
    for start in range(n - win + 1):
        Xw  = X[start:start + win]
        yw  = y[start:start + win]
        bw  = np.linalg.lstsq(Xw, yw, rcond=None)[0]
        roll_betas.append(bw[1])
        roll_dates.append(common_idx[start + win - 1])
    roll_betas = np.array(roll_betas)
    rolling_betas_dict[ticker] = (roll_dates, roll_betas)

    results_stocks[ticker] = {
        "alpha_daily":           round(float(alpha_d),   8),
        "alpha_annualized":      round(float(alpha_ann), 6),
        "beta_mkt":              round(float(beta_mkt),  6),
        "beta_smb":              round(float(beta_smb),  6),
        "beta_hml":              round(float(beta_hml),  6),
        "r_squared":             round(float(R2),        6),
        "adj_r_squared":         round(float(adj_R2),    6),
        "t_stat_alpha":          round(float(t_alpha),   4),
        "p_value_alpha":         round(float(p_alpha),   6),
        "t_stat_alpha_nw":       round(float(t_alpha_nw), 4),
        "p_value_alpha_nw":      round(float(p_alpha_nw), 6),
        "durbin_watson":         round(float(DW),         6),
        "information_ratio":     round(float(info_ratio), 6),
        "treynor_ratio":         round(float(treynor),    6),
        "ann_excess_return":     round(float(ann_excess_ret), 6),
        "rolling_beta_mkt_mean": round(float(np.mean(roll_betas)),        6),
        "rolling_beta_mkt_std":  round(float(np.std(roll_betas, ddof=1)), 6),
        "rolling_beta_mkt_min":  round(float(np.min(roll_betas)),         6),
        "rolling_beta_mkt_max":  round(float(np.max(roll_betas)),         6),
    }

# ─── Step 6: Alpha Ranking ───────────────────────────────────────────────────────
alpha_ranking = sorted(
    results_stocks.keys(),
    key=lambda t: results_stocks[t]['alpha_annualized'],
    reverse=True
)

# ─── Step 7: GRS Test ──────────────────────────────────────────────────────────
N_assets = len(tickers_sorted)
T        = n
K_fac    = 3

alpha_vec = np.array([results_stocks[t]['alpha_daily'] for t in tickers_sorted])

# MLE residual covariance (divide by T)
Sigma_hat = (residuals_matrix.T @ residuals_matrix) / T

# Factor means and covariance (MLE, divide by T)
F_mat   = np.column_stack([Mkt_RF, SMB, HML])          # (T, 3)
mu_f    = F_mat.mean(axis=0)
F_tilde = F_mat - mu_f
Omega_f = (F_tilde.T @ F_tilde) / T

GRS_num   = ((T - N_assets - K_fac) / N_assets)
quad_alpha = alpha_vec @ np.linalg.inv(Sigma_hat) @ alpha_vec
quad_f     = mu_f @ np.linalg.inv(Omega_f) @ mu_f
GRS_stat   = GRS_num * quad_alpha / (1 + quad_f)

df1 = N_assets              # 10
df2 = T - N_assets - K_fac  # 2502
grs_p = f_dist.sf(GRS_stat, df1, df2)

grs_test = {
    "grs_statistic": round(float(GRS_stat), 4),
    "grs_p_value":   round(float(grs_p),    6),
    "grs_rejected":  bool(grs_p < 0.05),
    "df1":           int(df1),
    "df2":           int(df2),
}

# ─── Step 8: VIF ──────────────────────────────────────────────────────────────
def compute_vif(factor_arr, other_arrs):
    """Regress factor_arr on other_arrs+const, return VIF."""
    Xv   = np.column_stack([np.ones(len(factor_arr))] + list(other_arrs))
    b, _, _, _ = np.linalg.lstsq(Xv, factor_arr, rcond=None)
    yhat = Xv @ b
    ss_res = np.sum((factor_arr - yhat)**2)
    ss_tot = np.sum((factor_arr - factor_arr.mean())**2)
    R2 = 1 - ss_res / ss_tot
    return 1 / (1 - R2)

vif_mkt = compute_vif(Mkt_RF, [SMB, HML])
vif_smb = compute_vif(SMB,    [Mkt_RF, HML])
vif_hml = compute_vif(HML,    [Mkt_RF, SMB])

factor_diagnostics = {
    "vif_mkt_rf": round(float(vif_mkt), 4),
    "vif_smb":    round(float(vif_smb), 4),
    "vif_hml":    round(float(vif_hml), 4),
    "nw_lag":     int(L),
}

# ─── Build results.json ────────────────────────────────────────────────────────
results = {
    "meta": {
        "trading_days": int(n),
        "start_date":   str(common_idx[0].date()),
        "end_date":     str(common_idx[-1].date()),
        "num_stocks":   len(tickers_sorted),
        "nw_lag":       int(L),
    },
    "stocks":         results_stocks,
    "alpha_ranking":  alpha_ranking,
    "grs_test":       grs_test,
    "factor_diagnostics": factor_diagnostics,
}

with open(f'{OUTPUT_DIR}/results.json', 'w') as f:
    json.dump(results, f, indent=2)
print("✓ results.json written")

# ─── Step 11b: regression_summary.csv ─────────────────────────────────────────
rows = []
for ticker in tickers_sorted:
    d = results_stocks[ticker]
    rows.append({
        'ticker':           ticker,
        'alpha_annualized': d['alpha_annualized'],
        'beta_mkt':         d['beta_mkt'],
        'beta_smb':         d['beta_smb'],
        'beta_hml':         d['beta_hml'],
        'r_squared':        d['r_squared'],
        'adj_r_squared':    d['adj_r_squared'],
        't_stat_alpha':     d['t_stat_alpha'],
        'p_value_alpha':    d['p_value_alpha'],
        't_stat_alpha_nw':  d['t_stat_alpha_nw'],
        'p_value_alpha_nw': d['p_value_alpha_nw'],
        'durbin_watson':    d['durbin_watson'],
        'information_ratio':d['information_ratio'],
        'treynor_ratio':    d['treynor_ratio'],
    })
pd.DataFrame(rows).to_csv(f'{OUTPUT_DIR}/regression_summary.csv', index=False)
print("✓ regression_summary.csv written")

# ─── Step 11c: sector_summary.csv ─────────────────────────────────────────────
sec_rows = []
for sector in sorted(SECTOR_MAP.keys()):
    tks = SECTOR_MAP[sector]
    sec_rows.append({
        'sector':              sector,
        'avg_alpha_annualized': np.mean([results_stocks[t]['alpha_annualized'] for t in tks]),
        'avg_beta_mkt':         np.mean([results_stocks[t]['beta_mkt']         for t in tks]),
        'avg_r_squared':        np.mean([results_stocks[t]['r_squared']        for t in tks]),
    })
pd.DataFrame(sec_rows).to_csv(f'{OUTPUT_DIR}/sector_summary.csv', index=False)
print("✓ sector_summary.csv written")

# ─── Step 11d: rolling_betas.csv ──────────────────────────────────────────────
roll_df = pd.DataFrame({'date': rolling_betas_dict[tickers_sorted[0]][0]})
for ticker in tickers_sorted:
    roll_df[ticker] = rolling_betas_dict[ticker][1]
roll_df.to_csv(f'{OUTPUT_DIR}/rolling_betas.csv', index=False)
print("✓ rolling_betas.csv written")

# ─── Step 10a: Factor Loadings Bar Chart ──────────────────────────────────────
x = np.arange(len(tickers_sorted))
w = 0.25
fig, ax = plt.subplots(figsize=(14, 6))
ax.bar(x - w,   [results_stocks[t]['beta_mkt'] for t in tickers_sorted], w, label='β_mkt')
ax.bar(x,       [results_stocks[t]['beta_smb'] for t in tickers_sorted], w, label='β_smb')
ax.bar(x + w,   [results_stocks[t]['beta_hml'] for t in tickers_sorted], w, label='β_hml')
ax.set_xticks(x)
ax.set_xticklabels(tickers_sorted)
ax.axhline(0, color='black', linewidth=0.8)
ax.set_title('Fama-French 3-Factor Loadings')
ax.legend()
plt.tight_layout()
plt.savefig(f'{OUTPUT_DIR}/factor_loadings.png', dpi=150)
plt.close()
print("✓ factor_loadings.png written")

# ─── Step 10b: Alpha Bar Chart ────────────────────────────────────────────────
sorted_by_alpha = alpha_ranking.copy()   # already sorted descending
alphas_vals  = [results_stocks[t]['alpha_annualized'] for t in sorted_by_alpha]
nw_sig       = [results_stocks[t]['p_value_alpha_nw'] < 0.05 for t in sorted_by_alpha]
labels       = [t + ('*' if sig else '') for t, sig in zip(sorted_by_alpha, nw_sig)]
colors       = ['green' if a > 0 else 'red' for a in alphas_vals]

fig, ax = plt.subplots(figsize=(10, 7))
ax.barh(range(len(alphas_vals)), alphas_vals, color=colors)
ax.set_yticks(range(len(alphas_vals)))
ax.set_yticklabels(labels)
ax.axvline(0, color='black', linewidth=0.8)
ax.set_title("Annualized Jensen's Alpha (NW significance)")
ax.invert_yaxis()
plt.tight_layout()
plt.savefig(f'{OUTPUT_DIR}/alpha_chart.png', dpi=150)
plt.close()
print("✓ alpha_chart.png written")

# ─── Step 10c: R-squared Bar Chart ────────────────────────────────────────────
r2_vals = [results_stocks[t]['r_squared'] for t in tickers_sorted]
fig, ax = plt.subplots(figsize=(12, 5))
ax.bar(tickers_sorted, r2_vals)
ax.set_title('R-squared — Fama-French 3-Factor Model')
ax.set_ylim(0, 1)
plt.tight_layout()
plt.savefig(f'{OUTPUT_DIR}/r_squared_chart.png', dpi=150)
plt.close()
print("✓ r_squared_chart.png written")

# ─── Step 10d: Rolling Beta Time Series ───────────────────────────────────────
fig, ax = plt.subplots(figsize=(14, 6))
for ticker in tickers_sorted:
    dates, betas = rolling_betas_dict[ticker]
    ax.plot(dates, betas, label=ticker, linewidth=0.8)
ax.set_title('Rolling 252-Day Market Beta')
ax.legend(loc='upper right', fontsize=8, ncol=2)
ax.axhline(1, color='black', linestyle='--', linewidth=0.6)
plt.tight_layout()
plt.savefig(f'{OUTPUT_DIR}/rolling_betas.png', dpi=150)
plt.close()
print("✓ rolling_betas.png written")

print("\n=== Key Results ===")
print(f"NW lag: {L}")
print(f"Trading days: {n}")
print(f"\nAlpha ranking: {alpha_ranking}")
print(f"\nGRS stat: {grs_test['grs_statistic']}, p={grs_test['grs_p_value']}, rejected={grs_test['grs_rejected']}")
print(f"\nVIF: Mkt-RF={factor_diagnostics['vif_mkt_rf']}, SMB={factor_diagnostics['vif_smb']}, HML={factor_diagnostics['vif_hml']}")
print("\nSample stock values:")
for t in ['AAPL', 'MSFT', 'UNH', 'GS']:
    d = results_stocks[t]
    print(f"  {t}: alpha_ann={d['alpha_annualized']:.4f}, beta_mkt={d['beta_mkt']:.4f}, "
          f"R2={d['r_squared']:.4f}, t_nw={d['t_stat_alpha_nw']:.4f}, p_nw={d['p_value_alpha_nw']:.4f}")
