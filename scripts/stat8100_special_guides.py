Q5A_SPECIAL_GUIDE_HTML = r'''<section class="card-section paired-special-guide">
<h4>Special guide: Understanding paired data</h4>
<p>A paired design is used when two observations are linked to the same participant (or deliberately matched participants). It preserves the link and analyses the within-person difference. An independent two-sample test is for two unrelated groups.</p>
<h5>Example 1 — Maternal health: systolic blood pressure at ANC booking and 36 weeks</h5>
<p>Imagine a researcher measures systolic blood pressure (SBP) in 100 pregnant women at their first antenatal care booking and again at 36 weeks. Each woman contributes both measurements, matched by participant ID.</p>
<div style="overflow:auto"><table><thead><tr><th>Woman</th><th>Booking SBP (mmHg)</th><th>36-week SBP (mmHg)</th><th>Change</th></tr></thead><tbody>
<tr><td>001</td><td>110</td><td>120</td><td>+10</td></tr><tr><td>002</td><td>120</td><td>125</td><td>+5</td></tr><tr><td>003</td><td>130</td><td>135</td><td>+5</td></tr><tr><td>004</td><td>115</td><td>110</td><td>-5</td></tr><tr><td>005</td><td>125</td><td>130</td><td>+5</td></tr><tr><td>006</td><td>118</td><td>122</td><td>+4</td></tr>
</tbody></table></div>
<p class="muted">Illustrative values only. For each woman calculate d = SBP at 36 weeks − SBP at booking. Woman 001: 120 − 110 = +10 mmHg.</p>
<h5>Example 2 — MUST: glucose in at-risk students at the beginning and end of a semester</h5>
<p>Imagine a researcher recruits 50 MUST students identified as being at risk of elevated blood glucose. The same students are measured at the beginning and at the end of the semester.</p>
<div style="overflow:auto"><table><thead><tr><th>Student</th><th>Beginning (mmol/L)</th><th>End (mmol/L)</th><th>Change</th></tr></thead><tbody>
<tr><td>MUST001</td><td>5.8</td><td>5.4</td><td>-0.4</td></tr><tr><td>MUST002</td><td>6.2</td><td>6.5</td><td>+0.3</td></tr><tr><td>MUST003</td><td>5.9</td><td>5.6</td><td>-0.3</td></tr><tr><td>MUST004</td><td>6.5</td><td>6.1</td><td>-0.4</td></tr><tr><td>MUST005</td><td>6.1</td><td>6.3</td><td>+0.2</td></tr><tr><td>MUST006</td><td>5.7</td><td>5.2</td><td>-0.5</td></tr><tr><td>MUST007</td><td>6.4</td><td>6.0</td><td>-0.4</td></tr><tr><td>MUST008</td><td>5.9</td><td>6.2</td><td>+0.3</td></tr>
</tbody></table></div>
<p class="muted">These eight records are hypothetical teaching data. Calculate d = glucose at end − glucose at beginning. A negative value means glucose decreased; a positive value means it increased; zero means no change.</p>
<h5>Hypotheses for the MUST example</h5>
<p>Let μd represent the population mean within-student difference. H₀: μd = 0 (no mean change). H₁: μd ≠ 0 (a mean change in either direction). A two-sided alternative is suitable when the question asks whether glucose changed without specifying the direction in advance.</p>
<h5>Why an independent two-sample test is inappropriate</h5>
<p>An independent test assumes observations in one group are unrelated to observations in the other. That assumption fails when the same women or students are measured twice: measurements from one participant are usually correlated. Treating them as unrelated discards the matching and can produce incorrect standard errors, confidence intervals and p-values. A paired test compares each participant with themselves.</p>
<p>If one group of students were measured at the beginning and a completely different group at the end, the groups would be independent and an independent-samples method could be appropriate.</p>
<h5>Choosing the test</h5>
<table><thead><tr><th>Study design and data</th><th>Appropriate test</th></tr></thead><tbody>
<tr><td>Same participants twice; paired differences approximately normal</td><td>Paired t-test</td></tr>
<tr><td>Same participants twice; differences markedly non-normal and signed-rank assumptions reasonable</td><td>Wilcoxon signed-rank test</td></tr>
<tr><td>Two unrelated groups; continuous outcome and suitable assumptions</td><td>Independent-samples t-test (often Welch's)</td></tr>
<tr><td>Two unrelated groups; suitable rank-based alternative</td><td>Mann–Whitney U / Wilcoxon rank-sum test</td></tr>
</tbody></table>
<p><strong>Important:</strong> For a paired t-test, assess normality of the within-participant differences, not the two original measurement columns separately. The pairs themselves should be independent. Interpret the Wilcoxon signed-rank test according to its assumptions; it is not automatically a test of medians in every distribution.</p>
<h5>Practical checks</h5>
<ol><li>Match baseline and follow-up measurements using a unique participant ID.</li><li>Confirm one valid measurement at each time point per participant.</li><li>Use comparable measurement procedures and units; for glucose, document fasting status and measurement method.</li><li>Calculate differences in one consistent direction, such as follow-up minus baseline.</li><li>Report the number of complete pairs and missing follow-up measurements.</li><li>Assess the distribution of paired differences and inspect outliers.</li><li>Do not claim the semester caused a glucose change from a significant test alone.</li><li>Do not generalise results from at-risk students automatically to all MUST students.</li></ol>
<h5>Suggested practical response</h5>
<blockquote><p>A paired test is appropriate because the outcome is measured twice in the same participants: at baseline and at follow-up. Each baseline value is linked to the follow-up value for the same participant, so the observations are dependent rather than independent. The analysis calculates a within-participant difference and tests whether the mean difference is zero. An independent two-sample test would be inappropriate because it assumes unrelated observations and ignores the correlation between repeated measurements.</p></blockquote>
<p>In the ANC example, each pregnant woman is measured at booking and at 36 weeks. In the MUST example, each at-risk student is measured at the beginning and end of the semester. In both designs, each participant acts as their own comparison.</p>
<p><strong>Remember:</strong> same participant measured twice = paired data; different unrelated participants in each group = independent data.</p>
</section>'''


Q10E_SPECIAL_GUIDE_HTML = r'''<section class="card-section cox-special-guide">
<h4>Special guide: Cox regression for 28-day neonatal mortality</h4>
<h5>The question it answers</h5>
<p>Imagine following 1,000 newborns at a hospital in Southern Malawi during their first 28 days. You want to know which factors are associated with a higher or lower rate of death, while also taking account of <strong>when</strong> death occurs. Does the event happen on day 3 or day 20? Cox regression uses both the event indicator and the observed follow-up time.</p>
<p>This is a hypothetical teaching scenario. The code below generates simulated data; it does not contain real Malawi neonatal outcomes or estimate local mortality.</p>
<h5>Why not just count deaths?</h5>
<ol>
<li><strong>Timing matters.</strong> A death on day 1 and a death on day 27 contribute different follow-up histories.</li>
<li><strong>Follow-up may be incomplete.</strong> If a family cannot be contacted after day 10, the infant's outcome after day 10 is unknown. That observation is censored at the last known follow-up time; it is not automatically a death or a confirmed 28-day survivor. Cox regression can use the known time at risk, provided the censoring process is appropriately non-informative after accounting for the model.</li>
</ol>
<h5>What is the hazard?</h5>
<p>The <strong>hazard</strong> is the instantaneous event rate at a particular time among infants who have remained alive and under observation up to that time. It is not the same as the cumulative probability of dying over all 28 days.</p>
<h5>The core idea: baseline hazard multiplied by exposure effects</h5>
<p>The Cox model allows the baseline hazard to vary over time without specifying its exact shape. Each covariate multiplies that baseline hazard by an estimated factor. This is why the model is called <strong>semi-parametric</strong>.</p>
<h5>Hazard ratio (HR): how to interpret it</h5>
<table><thead><tr><th>HR</th><th>Interpretation</th></tr></thead><tbody>
<tr><td>1.0</td><td>No difference in the instantaneous hazard, conditional on the model.</td></tr>
<tr><td>2.0</td><td>Twice the instantaneous hazard at a given time.</td></tr>
<tr><td>0.5</td><td>Half the instantaneous hazard at a given time.</td></tr>
</tbody></table>
<p><strong>Illustrative interpretation of the simulated model:</strong> if low birth weight has an adjusted HR near 2.7, infants with low birth weight have about 2.7 times the instantaneous hazard of death compared with infants without low birth weight, at the same time and holding the other included factors constant. If kangaroo mother care (KMC) has an adjusted HR near 0.5, the estimated instantaneous hazard is about half as high among infants recorded as receiving KMC, conditional on the other model variables.</p>
<p>The data-generating coefficients in this demonstration are set to 1.0 for low birth weight, 0.5 for home delivery, 0.4 for maternal HIV and −0.7 for KMC. Their corresponding underlying hazard multipliers are exp(coefficient): approximately 2.72, 1.65, 1.49 and 0.50. Fitted estimates from a finite simulated sample will vary around these values.</p>
<h5>Two important cautions</h5>
<ol>
<li><strong>HR is not “times more likely to die”.</strong> An HR of 2.7 describes the instantaneous hazard ratio, not a 2.7-fold increase in the overall 28-day probability of death.</li>
<li><strong>Read the confidence interval.</strong> An HR of 1.6 with a 95% CI of 1.1–2.3 is compatible with a range of effect sizes. If the interval includes 1.0, the data are compatible with no hazard difference at the 5% level, subject to the model and sampling assumptions.</li>
</ol>
<h5>The proportional hazards assumption</h5>
<p>The model assumes each covariate's hazard ratio is constant over follow-up. For example, an HR of 2.7 for low birth weight is assumed to apply at day 2 and day 20. If the association is much stronger in the first few days and weaker later, this assumption may be violated. Use Schoenfeld-residual-based diagnostics, including the test below and the model's <code>check_assumptions</code> output. A non-significant test is not proof that the assumption is true; consider plots, study knowledge and statistical power. If the assumption is not plausible, possible approaches include stratification, time-varying effects or splitting follow-up into clinically justified periods.</p>
<h5>Other assumptions and design considerations</h5>
<ul>
<li><strong>Censoring is non-informative, conditional on the model:</strong> infants lost to follow-up should not have systematically different unobserved event risks after accounting for measured variables. If the sickest families are more likely to become unreachable, estimates may be biased.</li>
<li><strong>Independence:</strong> infants should contribute independent observations. If infants are clustered within facilities, account for clustering (for example, with an appropriate robust variance or multilevel approach).</li>
<li><strong>Enough events:</strong> model complexity must be supported by the number of deaths. “Ten events per predictor” is only a rough historical rule, not a universal guarantee; sparse events can produce unstable estimates.</li>
<li><strong>Avoid inappropriate adjustment:</strong> adjusting for a mediator on the pathway between an exposure and death can change the question being estimated and may obscure part of the association.</li>
<li><strong>Association is not automatically causation:</strong> observational differences in KMC receipt, place of delivery or maternal HIV status may reflect confounding and selection.</li>
</ul>
<h5>Run the complete simulated example</h5>
<p>Run this in a Jupyter notebook. It creates its own 1,000-infant simulated dataset, follows each infant until death or day 28, treats infants without an observed death by day 28 as administratively right-censored, fits crude and mutually adjusted Cox models, checks proportional hazards, prints four publication-style tables plus a model summary, and saves the tables to an Excel workbook. The day-10 loss-to-follow-up example above explains censoring conceptually; this particular simulation does not generate early loss to follow-up. It does not use the shared STAT 8100 uploader or replace the original Q10(e) readmission model.</p>
<p class="setup-note">One-time installation if needed: <code>%pip install lifelines openpyxl</code>. Restart the kernel if Jupyter requests it. The main practical Q10(e) example continues to use statsmodels; this is an additional lifelines demonstration.</p>
<div class="code-wrap"><div class="code-head"><span>Q10(e) · Simulated neonatal survival analysis · Python</span><span class="code-actions"><button class="copy-code" type="button">Copy code</button></span></div><pre><code class="language-python"># Optional one-time installation in Jupyter:
# %pip install lifelines openpyxl

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter
from scipy.stats import chi2_contingency, fisher_exact
from lifelines.statistics import proportional_hazard_test

# Independent, reproducible simulated neonatal cohort.
# Names are prefixed so this example does not overwrite Q10e's existing objects.
rng = np.random.default_rng(42)
n = 1000

cox_demo_df = pd.DataFrame({
    "low_birth_weight": rng.binomial(1, 0.25, n),
    "home_delivery": rng.binomial(1, 0.15, n),
    "maternal_hiv": rng.binomial(1, 0.10, n),
    "kmc": rng.binomial(1, 0.40, n),
})

lin = (
    1.0 * cox_demo_df.low_birth_weight
    + 0.5 * cox_demo_df.home_delivery
    + 0.4 * cox_demo_df.maternal_hiv
    - 0.7 * cox_demo_df.kmc
)

t_death = rng.exponential(1 / (0.003 * np.exp(lin)))
cox_demo_df["time"] = np.minimum(t_death, 28)
cox_demo_df["died"] = (t_death &lt;= 28).astype(int)

cox_demo_model = CoxPHFitter()
cox_demo_model.fit(cox_demo_df, duration_col="time", event_col="died")
cox_demo_model.print_summary()
cox_demo_model.check_assumptions(cox_demo_df, p_value_threshold=0.05)

COX_LABELS = {
    "low_birth_weight": "Low birth weight (&lt;2.5 kg)",
    "home_delivery": "Home delivery before referral",
    "maternal_hiv": "Maternal HIV positive",
    "kmc": "Kangaroo mother care received",
}
COX_VARS = list(COX_LABELS)


def cox_demo_fmt_p(p):
    return "&lt;0.001" if p &lt; 0.001 else f"{p:.3f}"


def cox_demo_fmt_hr(hr, lo, hi):
    return f"{hr:.2f} ({lo:.2f}-{hi:.2f})"


def cox_demo_table1(data):
    rows = []
    n_all = len(data)
    n_dead = int(data["died"].sum())
    n_alive = n_all - n_dead
    rows.append({
        "Characteristic": "Number of neonates",
        f"Total (n={n_all})": n_all,
        f"Died (n={n_dead})": n_dead,
        f"Survived/censored (n={n_alive})": n_alive,
        "p-value": "",
    })
    for v in COX_VARS:
        ct = pd.crosstab(data[v], data["died"]).reindex(
            index=[0, 1], columns=[0, 1], fill_value=0
        )
        expected = chi2_contingency(ct, correction=False)[3]
        p = (
            fisher_exact(ct)[1]
            if (expected &lt; 5).any()
            else chi2_contingency(ct)[1]
        )
        yes_dead, yes_alive = ct.loc[1, 1], ct.loc[1, 0]
        rows.append({
            "Characteristic": f"{COX_LABELS[v]}, n (%)",
            f"Total (n={n_all})": (
                f"{yes_dead + yes_alive} "
                f"({100 * (yes_dead + yes_alive) / n_all:.1f})"
            ),
            f"Died (n={n_dead})": (
                f"{yes_dead} ({100 * yes_dead / n_dead:.1f})"
                if n_dead else f"{yes_dead} (not estimable)"
            ),
            f"Survived/censored (n={n_alive})": (
                f"{yes_alive} ({100 * yes_alive / n_alive:.1f})"
                if n_alive else f"{yes_alive} (not estimable)"
            ),
            "p-value": cox_demo_fmt_p(p),
        })
    return pd.DataFrame(rows)


def cox_demo_table_rates(data):
    rows = []
    for v in COX_VARS:
        for level, name in [(1, "Yes"), (0, "No")]:
            sub = data[data[v] == level]
            events = int(sub["died"].sum())
            pdays = sub["time"].sum()
            rate = 1000 * events / pdays
            se = 1 / np.sqrt(events) if events &gt; 0 else np.nan
            lo, hi = (
                (rate * np.exp(-1.96 * se), rate * np.exp(1.96 * se))
                if events &gt; 0 else (np.nan, np.nan)
            )
            rows.append({
                "Factor": COX_LABELS[v],
                "Level": name,
                "Neonates": len(sub),
                "Deaths": events,
                "Person-days": f"{pdays:,.0f}",
                "Rate per 1,000 person-days (95% CI)": (
                    f"{rate:.1f} ({lo:.1f}-{hi:.1f})"
                    if events &gt; 0 else f"{rate:.1f} (CI not estimable: zero events)"
                ),
            })
    return pd.DataFrame(rows)


def cox_demo_table_cox(data, adjusted_model):
    rows = []
    adj = adjusted_model.summary
    for v in COX_VARS:
        crude_model = CoxPHFitter().fit(
            data[[v, "time", "died"]],
            duration_col="time",
            event_col="died",
        )
        c = crude_model.summary.loc[v]
        a = adj.loc[v]
        rows.append({
            "Factor": COX_LABELS[v],
            "Crude HR (95% CI)": cox_demo_fmt_hr(
                c["exp(coef)"], c["exp(coef) lower 95%"],
                c["exp(coef) upper 95%"]
            ),
            "p-value (crude)": cox_demo_fmt_p(c["p"]),
            "Adjusted HR (95% CI)": cox_demo_fmt_hr(
                a["exp(coef)"], a["exp(coef) lower 95%"],
                a["exp(coef) upper 95%"]
            ),
            "p-value (adjusted)": cox_demo_fmt_p(a["p"]),
        })
    return pd.DataFrame(rows)


def cox_demo_table_diagnostics(data, model):
    ph = proportional_hazard_test(
        model, data, time_transform="rank"
    ).summary
    ph_tab = pd.DataFrame({
        "Factor": [COX_LABELS[v] for v in ph.index],
        "Chi-square": ph["test_statistic"].round(2).values,
        "p-value": [cox_demo_fmt_p(p) for p in ph["p"]],
        "Proportional hazards": [
            "No evidence of violation" if p &gt;= 0.05 else "Potential violation"
            for p in ph["p"]
        ],
    })
    fit = pd.DataFrame({
        "Statistic": [
            "Neonates analysed", "Deaths (events)",
            "Events per predictor", "Concordance (C-index)",
            "Likelihood ratio test p-value", "Partial AIC",
        ],
        "Value": [
            len(data), int(data["died"].sum()),
            f"{data['died'].sum() / len(COX_VARS):.1f}",
            f"{model.concordance_index_:.3f}",
            cox_demo_fmt_p(model.log_likelihood_ratio_test().p_value),
            f"{model.AIC_partial_:.1f}",
        ],
    })
    return ph_tab, fit


cox_demo_t1 = cox_demo_table1(cox_demo_df)
cox_demo_t2 = cox_demo_table_rates(cox_demo_df)
cox_demo_t3 = cox_demo_table_cox(cox_demo_df, cox_demo_model)
cox_demo_t4_ph, cox_demo_t4_fit = cox_demo_table_diagnostics(
    cox_demo_df, cox_demo_model
)

for title, tab in [
    ("TABLE 1. Characteristics of neonates by 28-day outcome", cox_demo_t1),
    ("TABLE 2. Neonatal mortality rate by exposure", cox_demo_t2),
    ("TABLE 3. Crude and adjusted hazard ratios for neonatal death (Cox model)", cox_demo_t3),
    ("TABLE 4a. Proportional hazards assumption (Schoenfeld residuals)", cox_demo_t4_ph),
    ("TABLE 4b. Model summary", cox_demo_t4_fit),
]:
    print("\n" + title)
    print(tab.to_string(index=False))

print(
    "\nNote: HR = hazard ratio; CI = confidence interval. Adjusted HRs are "
    "mutually adjusted for all factors listed. Simulated data."
)

cox_demo_tables = {
    "Table1_Characteristics": cox_demo_t1,
    "Table2_Rates": cox_demo_t2,
    "Table3_CoxHR": cox_demo_t3,
    "Table4a_PH_test": cox_demo_t4_ph,
    "Table4b_Fit": cox_demo_t4_fit,
}
try:
    with pd.ExcelWriter("q10e_neonatal_cox_demo_tables.xlsx") as xl:
        for name, tab in cox_demo_tables.items():
            tab.to_excel(xl, sheet_name=name[:31], index=False)
    print("Saved q10e_neonatal_cox_demo_tables.xlsx")
except ImportError:
    for name, tab in cox_demo_tables.items():
        tab.to_csv(f"q10e_{name}.csv", index=False)
    print("openpyxl not installed: saved each table as CSV instead")</code></pre></div>
<h5>How to read the tables</h5>
<ul>
<li><strong>Table 1:</strong> describes the simulated exposure characteristics overall and by whether death was observed during follow-up. The p-values are unadjusted group comparisons, not causal tests.</li>
<li><strong>Table 2:</strong> reports deaths per 1,000 person-days by exposure level. These are crude incidence rates, not hazard ratios.</li>
<li><strong>Table 3:</strong> compares crude HRs with adjusted HRs. Each adjusted HR controls for the other three listed exposures.</li>
<li><strong>Table 4a:</strong> reports the Schoenfeld-residual proportional-hazards test. A small p-value flags possible non-proportionality and should prompt inspection, not automatic acceptance or rejection of the model.</li>
<li><strong>Table 4b:</strong> summarises sample size, events, events per predictor, concordance, likelihood-ratio test and partial AIC. These statistics answer different questions and should not be interpreted as substitutes for checking model assumptions.</li>
</ul>
<p><strong>One-sentence summary:</strong> Cox regression estimates how measured factors multiply the moment-to-moment hazard of an event, using both event status and follow-up time, including appropriately censored observations, while relying on the proportional hazards assumption.</p>
</section>'''


Q7_CHI_SQUARE_SPECIAL_GUIDE_HTML = r'''<section class="card-section chi-square-special-guide">
<h4>Special guide: Geophagy in pregnancy and maternal-newborn outcomes</h4>
<p class="muted"><strong>Teaching data only:</strong> all figures are simulated and are not real Malawi estimates.</p>
<h5>The study</h5>
<p><strong>Title:</strong> Association between geophagy (deliberate soil or clay eating at least weekly during the current pregnancy) and anaemia, soil-transmitted helminth (STH) infection, and low birth weight among pregnant women in Southern Malawi.</p>
<p><strong>Design:</strong> Cross-sectional study of 400 women attending antenatal clinics, with birth weight recorded at delivery. Geophagy: Yes, 120 (30%); No, 280 (70%). Outcomes: anaemia (haemoglobin &lt;11 g/dL), STH infection on stool examination, and low birth weight (&lt;2.5 kg).</p>
<h5>Hypotheses and multiple testing</h5>
<p>For each outcome, H₀: geophagy and the outcome are independent; H₁: they are associated. Set α=0.05. With three outcomes, use the Bonferroni threshold α=0.05/3=0.0167 per test.</p>
<h5>Primary analysis: geophagy and anaemia</h5>
<div class="table-wrap"><table><thead><tr><th></th><th>Anaemic</th><th>Not anaemic</th><th>Total</th></tr></thead><tbody>
<tr><th>Geophagy</th><td>66 (55%)</td><td>54</td><td>120</td></tr><tr><th>No geophagy</th><td>98 (35%)</td><td>182</td><td>280</td></tr><tr><th>Total</th><td>164</td><td>236</td><td>400</td></tr></tbody></table></div>
<p>Expected count = (row total × column total) / grand total. Expected counts are 49.2, 70.8, 114.8 and 165.2, respectively.</p>
<p><strong>χ² = Σ (O−E)²/E</strong>. The four contributions are 5.74, 3.99, 2.46 and 1.71. Therefore χ²≈13.89, df=1, p&lt;0.001. Reject H₀ at both 0.05 and the Bonferroni-adjusted 0.0167 threshold.</p>
<ul><li>Risk ratio = 55% / 35% = <strong>1.57</strong>.</li><li>Odds ratio = (66×182)/(54×98) = <strong>2.27</strong> (95% CI 1.47–3.51).</li><li>Phi = √(13.89/400) = <strong>0.19</strong>, a small-to-moderate association.</li></ul>
<h5>Secondary outcomes</h5>
<div class="table-wrap"><table><thead><tr><th>Outcome</th><th>Geophagy (n=120)</th><th>No geophagy (n=280)</th><th>χ² (df=1)</th><th>p</th><th>OR</th></tr></thead><tbody>
<tr><th>Anaemia</th><td>66 (55%)</td><td>98 (35%)</td><td>13.89</td><td>&lt;0.001</td><td>2.27 (1.47–3.51)</td></tr>
<tr><th>STH infection</th><td>42 (35%)</td><td>56 (20%)</td><td>10.22</td><td>0.001</td><td>2.15</td></tr>
<tr><th>Low birth weight</th><td>24 (20%)</td><td>28 (10%)</td><td>7.43</td><td>0.006</td><td>2.25</td></tr></tbody></table></div>
<p>All three p-values are below 0.0167. The Bonferroni procedure controls the family-wise error rate across these three tests.</p>
<h5>Suggested reporting sentence</h5>
<blockquote><p>Anaemia was more prevalent among women practising geophagy (55.0%) than among those who did not (35.0%), χ²(1, N=400)=13.89, p&lt;0.001; OR=2.27, 95% CI 1.47–3.51.</p></blockquote>
<h5>Python example</h5>
<p>This script calculates Pearson chi-square tests without Yates' continuity correction, odds ratios and Wald 95% confidence intervals, and applies the Bonferroni threshold.</p>
<pre><code>import numpy as np
from scipy.stats import chi2_contingency

outcomes = {
    "Anaemia":          np.array([[66, 54], [98, 182]]),
    "STH infection":    np.array([[42, 78], [56, 224]]),
    "Low birth weight": np.array([[24, 96], [28, 252]]),
}

alpha = 0.05 / len(outcomes)

for name, obs in outcomes.items():
    chi2, p, dof, expected = chi2_contingency(obs, correction=False)
    a, b = obs[0]
    c, d = obs[1]
    or_ = (a * d) / (b * c)
    se = np.sqrt(1/a + 1/b + 1/c + 1/d)
    lo, hi = np.exp(np.log(or_) + np.array([-1.96, 1.96]) * se)
    decision = "significant" if p &lt; alpha else "not significant"
    print(
        f"{name:17s} chi2={chi2:5.2f}  p={p:.4f}  "
        f"OR={or_:.2f} ({lo:.2f}-{hi:.2f})  "
        f"{decision} at alpha={alpha:.3f}"
    )</code></pre>
<h5>Assumptions to check</h5>
<ol><li><strong>Independent observations.</strong> Women from the same clinic or village may share customs; clustering may need to be accounted for.</li><li><strong>Expected counts.</strong> All expected cells should generally be at least 5. The smallest expected count here is 15.6 in the low-birth-weight table; if expected counts are sparse, consider Fisher's exact test for a 2×2 table.</li><li><strong>Mutually exclusive categories.</strong> Each woman contributes to exactly one cell in each table.</li><li><strong>Use raw counts.</strong> Enter counts, not percentages, into the contingency table.</li></ol>
<h5>Interpretation and limitations</h5>
<ul><li><strong>Direction of cause is unclear.</strong> Iron deficiency may contribute to pica cravings, while soil may also affect iron availability. A cross-sectional design cannot establish which came first.</li><li><strong>Confounding is likely.</strong> Poverty, food insecurity, malaria, HIV, parity and diet may be related to both geophagy and outcomes. Chi-square does not adjust for these factors; a next step may be multivariable logistic regression to estimate adjusted odds ratios.</li><li><strong>Outcomes may be linked.</strong> STH infection, anaemia and birth weight can be related. Treating the outcomes as independent scientific processes would be too simplistic; Bonferroni addresses multiple testing, not causal pathways.</li><li><strong>Measurement and ethics.</strong> Geophagy may be culturally accepted. Use neutral, non-stigmatising questions and explain confidentiality to reduce under-reporting.</li></ul>
<h5>Extension: frequency and trend</h5>
<p>Classify geophagy as never, occasional (less than weekly), and frequent (weekly or more). This gives a 3×2 table with df=2. A chi-square test for trend can assess whether anaemia prevalence changes systematically across ordered exposure categories.</p>
<p><strong>Next analytical step:</strong> use individual-level practice data to run the unadjusted chi-square analysis, followed by adjusted logistic regression. The simulated summary tables alone are not sufficient for adjusted regression.</p>
</section>'''



Q2B_IQR_CALCULATION_GUIDE_HTML = r'''<section class="card-section calculation-guide" aria-labelledby="q2b-iqr-guide">
<h4 id="q2b-iqr-guide">Worked calculation — understanding the interquartile range (IQR)</h4>
<p><strong>What does IQR measure?</strong> The interquartile range describes the spread of the middle 50% of observations. It is the distance from the first quartile to the third quartile. Unlike the full range, it is not strongly affected by a few unusually low or high values.</p>
<div class="calculation-steps">
<article class="calculation-step"><h5>Step 1 — Arrange the non-missing observations</h5>
<p>Work with one variable at a time. Exclude missing values for that variable only, then order the remaining values from smallest to largest. Age has 400 observed values; BMI has 390 because 10 BMI values are missing; haemoglobin has 382 because 18 values are missing.</p></article>
<article class="calculation-step"><h5>Step 2 — Find the two quartiles</h5>
<p><strong>Q<sub>1</sub></strong> is the 25th percentile: approximately one-quarter of observations are at or below it. <strong>Q<sub>3</sub></strong> is the 75th percentile: approximately three-quarters are at or below it. Software may interpolate between adjacent observations, so a quartile need not equal a value observed in the dataset.</p>
<div class="equation-panel"><div class="equation-line"><span>First quartile</span><strong>Q<sub>1</sub> = 25th percentile</strong></div><div class="equation-line"><span>Third quartile</span><strong>Q<sub>3</sub> = 75th percentile</strong></div></div></article>
<article class="calculation-step"><h5>Step 3 — Subtract Q<sub>1</sub> from Q<sub>3</sub></h5>
<p>The formula is:</p><div class="equation-panel equation-main"><strong>IQR = Q<sub>3</sub> − Q<sub>1</sub></strong><span>Upper quartile minus lower quartile</span></div>
<p><strong>Illustrative example only (not the ANC dataset's quartile endpoints):</strong> if Q<sub>1</sub> = 22 years and Q<sub>3</sub> = 30 years:</p>
<div class="equation-panel"><div class="equation-line"><span>Substitute</span><strong>IQR = 30 − 22</strong></div><div class="equation-line"><span>Calculate</span><strong>IQR = 8 years</strong></div></div>
<p>The middle half of this illustrative age distribution covers an 8-year interval, from 22 to 30 years.</p></article>
<article class="calculation-step"><h5>Step 4 — Read the actual Q2(b) results</h5>
<p>These are the verified IQRs calculated from the ANC teaching dataset. The example endpoints above are illustrative only.</p>
<div class="table-wrap"><table><thead><tr><th>Variable</th><th>Non-missing n</th><th>Observed IQR</th><th>Unit</th></tr></thead><tbody>
<tr><td>Age</td><td>400</td><td>8.00</td><td>years</td></tr><tr><td>BMI</td><td>390</td><td>5.65</td><td>kg/m²</td></tr><tr><td>Haemoglobin</td><td>382</td><td>1.975</td><td>g/dL</td></tr><tr><td>Gestational age</td><td>400</td><td>1.90</td><td>weeks</td></tr><tr><td>Birthweight</td><td>400</td><td>561.75</td><td>g</td></tr>
</tbody></table></div>
<p>For age, an IQR of 8 years means that the middle 50% of the 400 observed ages occupy an 8-year-wide interval. It is not the minimum-to-maximum age range.</p></article>
<article class="calculation-step"><h5>Step 5 — Distinguish IQR from the outlier rule</h5>
<p>IQR describes spread. It can also be used to construct screening limits for potential outliers:</p>
<div class="equation-panel"><div class="equation-line"><span>Lower fence</span><strong>Q<sub>1</sub> − 1.5 × IQR</strong></div><div class="equation-line"><span>Upper fence</span><strong>Q<sub>3</sub> + 1.5 × IQR</strong></div></div>
<p>Values outside these fences are flagged for inspection. A flag is not an instruction to delete the observation automatically.</p></article>
</div>
<div class="calculation-takeaway"><strong>Remember:</strong> calculate Q<sub>1</sub> and Q<sub>3</sub> for the same variable using its non-missing observations, then subtract Q<sub>1</sub> from Q<sub>3</sub>. Always report the IQR with its unit and non-missing sample size.</div>
</section>'''
