"""Autonomous simulated maternal research datasets and verified correlation analysis."""
from __future__ import annotations
import hashlib, json, math, re, secrets
from datetime import datetime, timezone
from typing import Any
import numpy as np
from scipy import stats

VARIABLES = {
    "maternal_age": ("Maternal age", "years", "continuous", ("maternal age", "age")),
    "birth_weight": ("Birth weight", "kg", "continuous", ("birth weight", "birthweight")),
    "gestational_age": ("Gestational age", "weeks", "continuous", ("gestational age", "gestation")),
    "haemoglobin": ("Haemoglobin", "g/dL", "continuous", ("haemoglobin", "hemoglobin", "hb")),
    "systolic_bp": ("Systolic blood pressure", "mmHg", "continuous", ("systolic blood pressure", "systolic bp", "sbp")),
    "bmi": ("Maternal BMI", "kg/m²", "continuous", ("body mass index", "bmi")),
    "parity": ("Parity", "births", "count", ("parity",)),
    "gravidity": ("Gravidity", "pregnancies", "count", ("gravidity",)),
    "antenatal_visits": ("Antenatal visits", "visits", "count", ("antenatal visits", "anc visits")),
    "apgar": ("Apgar score", "points", "ordinal", ("apgar",)),
}
EXTRA = {
    "hypertension": ("Hypertension", "binary", ("hypertension", "hypertensive")),
    "delivery_mode": ("Mode of delivery", "categorical", ("mode of delivery", "delivery mode")),
    "anxiety_level": ("Postpartum anxiety level", "ordinal", ("anxiety level", "postpartum anxiety")),
}

def _n(message: str) -> int:
    for pattern in (r"\b(?:of|for|with)\s+(\d{1,4})\s+(?:participants?|pregnant\s+women|women|patients?|people|subjects?|observations?)\b",
                    r"\b(\d{1,4})\s+(?:participants?|pregnant\s+women|women|patients?|people|subjects?|observations?)\b"):
        match = re.search(pattern, message, re.I)
        if match:
            return max(3, min(500, int(match.group(1))))
    return 20

def _variables(message: str) -> list[str]:
    found = [key for key, (_, _, _, aliases) in VARIABLES.items()
             if any(re.search(r"\b" + re.escape(alias) + r"\b", message, re.I) for alias in aliases)]
    if "gestational age" in message.casefold() and "maternal age" not in message.casefold():
        found = [key for key in found if key != "maternal_age"]
    return found if len(found) >= 2 else ["maternal_age", "birth_weight"]

def _column(key: str, n: int, rng: np.random.Generator) -> list[Any]:
    if key == "maternal_age": return np.rint(np.clip(rng.normal(28, 5.2, n), 18, 45)).astype(int).tolist()
    if key == "birth_weight": return np.round(np.clip(rng.normal(3.15, .46, n), 1, 5.2), 2).tolist()
    if key == "gestational_age": return np.round(np.clip(rng.normal(38, 2.1, n), 24, 42), 1).tolist()
    if key == "haemoglobin": return np.round(np.clip(rng.normal(11.2, 1.35, n), 5, 17), 1).tolist()
    if key == "systolic_bp": return np.rint(np.clip(rng.normal(115, 12, n), 75, 190)).astype(int).tolist()
    if key == "bmi": return np.round(np.clip(rng.normal(26, 5, n), 14, 50), 1).tolist()
    if key == "parity": return rng.poisson(1.4, n).clip(0, 8).astype(int).tolist()
    if key == "gravidity": return (rng.poisson(1.7, n).clip(0, 9) + 1).astype(int).tolist()
    if key == "antenatal_visits": return rng.poisson(4.5, n).clip(0, 12).astype(int).tolist()
    if key == "apgar": return rng.integers(1, 11, n).tolist()
    raise ValueError("Unsupported simulated variable.")

def generate_dataset(message: str, *, user_id: str, conversation_id: str) -> dict[str, Any]:
    n = _n(message)
    seed_match = re.search(r"\bseed\s*(?:=|:)?\s*(\d+)\b", message, re.I)
    seed = int(seed_match.group(1)) if seed_match else secrets.randbits(32)
    rng = np.random.default_rng(seed)
    variables = _variables(message)
    columns = {key: _column(key, n, rng) for key in variables}
    if "maternal_age" in columns and "birth_weight" in columns and re.search(r"\b(?:negative(?:ly)? correlated|inverse association)\b", message, re.I):
        age = np.asarray(columns["maternal_age"], dtype=float)
        z = (age - age.mean()) / (age.std() or 1)
        target = -0.45
        noise = rng.normal(0, 1, n)
        combined = target*z + math.sqrt(1-target**2)*noise
        combined = (combined - combined.mean()) / (combined.std() or 1)
        columns["birth_weight"] = np.round(np.clip(3.15 + .46*combined, 1, 5.2), 2).tolist()
    elif "maternal_age" in columns and "birth_weight" in columns and re.search(r"\b(?:weak(?:er)? correlation|weakly correlated)\b", message, re.I):
        age = np.asarray(columns["maternal_age"], dtype=float)
        z = (age - age.mean()) / (age.std() or 1)
        combined = .20*z + math.sqrt(1-.20**2)*rng.normal(0, 1, n)
        combined = (combined-combined.mean())/(combined.std() or 1)
        columns["birth_weight"] = np.round(np.clip(3.15 + .46*combined, 1, 5.2), 2).tolist()
    elif "gestational_age" in columns and "birth_weight" in columns:
        ga = np.asarray(columns["gestational_age"], dtype=float)
        columns["birth_weight"] = np.round(np.clip(3.15 + .095*(ga-38) + rng.normal(0, .34, n), 1, 5.2), 2).tolist()
    extra_labels = {}
    for key, (label, kind, aliases) in EXTRA.items():
        if any(alias in message.casefold() for alias in aliases):
            if key == "hypertension": columns[key] = rng.choice(["No", "Yes"], n, p=[.82, .18]).tolist()
            elif key == "delivery_mode": columns[key] = rng.choice(["Vaginal", "Caesarean"], n, p=[.72, .28]).tolist()
            else: columns[key] = rng.choice(["Low", "Moderate", "High"], n, p=[.55, .30, .15]).tolist()
            extra_labels[key] = label
    miss_pct = re.search(r"\b(\d{1,3})\s*(?:%|percent)\s+missing\b", message, re.I)
    miss_count = re.search(r"\b(\d{1,3})\s+missing\s+(?:values?|observations?)\b", message, re.I)
    missing_n = min(n-1, round(n*min(100, int(miss_pct.group(1)))/100)) if miss_pct else (
        min(n-1, int(miss_count.group(1))) if miss_count else (
            max(1, round(n*.05)) if re.search(r"\b(?:with|introduce|include)\s+(?:some|intentional)?\s*missing\b", message, re.I) else 0))
    missing_cells = []
    numeric_keys = list(variables)
    if missing_n and numeric_keys:
        for pos in rng.choice(n*len(numeric_keys), size=min(missing_n, n*len(numeric_keys)), replace=False):
            row, col = divmod(int(pos), len(numeric_keys))
            columns[numeric_keys[col]][row] = None
            missing_cells.append({"participant_id": f"P{row+1:02d}", "variable": numeric_keys[col]})
    participants = []
    for i in range(n):
        row = {"Participant": f"P{i+1:02d}"}
        for key in variables: row[VARIABLES[key][0]] = columns[key][i]
        for key, label in extra_labels.items(): row[label] = columns[key][i]
        participants.append(row)
    return {"dataset_id": hashlib.sha256(f"{user_id}:{conversation_id}:{seed}".encode()).hexdigest()[:24],
            "created_at": datetime.now(timezone.utc).isoformat(), "seed": seed, "n_requested": n,
            "participants": participants, "variables": variables, "columns": columns,
            "extra_labels": extra_labels, "missing_cells": missing_cells, "simulated": True,
            "description": "Synthetic teaching data only; not collected from real people or clinical records."}

def _fmt(value: float | None, digits: int = 4) -> str:
    return "Not estimable" if value is None or not math.isfinite(float(value)) else f"{float(value):.{digits}f}"

def _p(value: float) -> str:
    if value <= 0:
        return "<1e-300 (numerical underflow)"
    return f"{value:.3e}" if value < .0001 else f"{value:.4f}"

def _strength(value: float) -> str:
    a = abs(value)
    strength = "very weak" if a < .20 else "weak" if a < .40 else "moderate" if a < .60 else "strong" if a < .80 else "very strong"
    return f"{strength} {'positive' if value > 0 else 'negative' if value < 0 else 'zero'} association"

def analyse_correlation(dataset: dict[str, Any]) -> dict[str, Any]:
    keys = dataset.get("variables", [])
    if len(keys) < 2: raise ValueError("At least two numeric variables are required.")
    x0, y0 = dataset["columns"][keys[0]], dataset["columns"][keys[1]]
    pairs = [(i, float(x), float(y)) for i,(x,y) in enumerate(zip(x0,y0), start=1) if x is not None and y is not None and math.isfinite(float(x)) and math.isfinite(float(y))]
    if len(pairs) < 3: raise ValueError("At least three complete paired observations are required after excluding missing pairs.")
    x, y = np.asarray([p[1] for p in pairs]), np.asarray([p[2] for p in pairs])
    n = len(x)
    if np.ptp(x) == 0 or np.ptp(y) == 0: raise ValueError("Correlation is undefined when either variable has zero variance.")
    pr, sr, kr = stats.pearsonr(x,y), stats.spearmanr(x,y), stats.kendalltau(x,y)
    xb, yb = float(x.mean()), float(y.mean())
    dx, dy = x-xb, y-yb
    dx2, dy2, cross = dx**2, dy**2, dx*dy
    sumx, sumy, sumcross = float(dx2.sum()), float(dy2.sum()), float(cross.sum())
    manual = sumcross/math.sqrt(sumx*sumy)
    rx, ry = stats.rankdata(x,method="average"), stats.rankdata(y,method="average")
    rank_dx, rank_dy = rx-rx.mean(), ry-ry.mean()
    rank_sum_x2, rank_sum_y2 = float((rank_dx**2).sum()), float((rank_dy**2).sum())
    rank_sum_cross = float((rank_dx*rank_dy).sum())
    rank_manual = rank_sum_cross/math.sqrt(rank_sum_x2*rank_sum_y2)
    d = rx-ry
    ci = pr.confidence_interval(confidence_level=.95)
    tied_x, tied_y = len(np.unique(x)) < n, len(np.unique(y)) < n
    return {"x_key":keys[0],"y_key":keys[1],"x_label":VARIABLES[keys[0]][0],"y_label":VARIABLES[keys[1]][0],
        "x_unit":VARIABLES[keys[0]][1],"y_unit":VARIABLES[keys[1]][1],"n":n,"df":n-2,"x":x.tolist(),"y":y.tolist(),
        "x_mean":xb,"y_mean":yb,"sum_x2":sumx,"sum_y2":sumy,"sum_cross":sumcross,"pearson":float(pr.statistic),
        "pearson_manual":manual,"pearson_p":float(pr.pvalue),"pearson_ci95":[float(ci.low),float(ci.high)],
        "spearman":float(sr.statistic),"spearman_p":float(sr.pvalue),"kendall":float(kr.statistic),"kendall_p":float(kr.pvalue),
        "rank_x":rx.tolist(),"rank_y":ry.tolist(),"d":d.tolist(),"d2":(d**2).tolist(),"sum_d2":float((d**2).sum()),
        "rank_mean_x":float(rx.mean()),"rank_mean_y":float(ry.mean()),"rank_sum_x2":rank_sum_x2,"rank_sum_y2":rank_sum_y2,"rank_sum_cross":rank_sum_cross,"spearman_manual":rank_manual,
        "tied_x":tied_x,"tied_y":tied_y,"has_ties":tied_x or tied_y,
        "pearson_rows":[{"id":f"P{pairs[i][0]:02d}","x":float(x[i]),"y":float(y[i]),"dx":float(dx[i]),"dy":float(dy[i]),
            "dx2":float(dx2[i]),"dy2":float(dy2[i]),"cross":float(cross[i])} for i in range(n)],
        "rank_rows":[{"id":f"P{pairs[i][0]:02d}","x":float(x[i]),"y":float(y[i]),"rx":float(rx[i]),"ry":float(ry[i]),
            "d":float(d[i]),"d2":float(d[i]**2)} for i in range(n)]}

def _dataset_table(dataset: dict[str, Any]) -> str:
    rows=dataset["participants"]; headers=list(rows[0])
    out=["| "+" | ".join(headers)+" |","| "+" | ".join("---" for _ in headers)+" |"]
    for row in rows: out.append("| "+" | ".join("—" if row[h] is None else str(row[h]) for h in headers)+" |")
    return "\n".join(out)

def render_dataset(dataset: dict[str, Any]) -> str:
    keys=dataset["variables"]
    result=analyse_correlation(dataset)
    xspec,yspec=VARIABLES[keys[0]],VARIABLES[keys[1]]
    n,df=result["n"],result["df"]
    lines=["# SIMULATED DATA — NOT REAL PATIENT RECORDS", "", dataset["description"],
        "", f"**Research context:** Illustrative maternal-health teaching cohort; {dataset['n_requested']} simulated participants.",
        f"**Variables:** {xspec[0]} ({xspec[1]}) and {yspec[0]} ({yspec[1]}).",
        "",
        "| Variable | Type | Measurement scale |",
        "| --- | --- | --- |",
        *[f"| {VARIABLES[key][0]} | {VARIABLES[key][2]} | {'ordinal' if VARIABLES[key][2] == 'ordinal' else 'ratio'} |" for key in dataset["variables"]],
        *[f"| {label} | {('binary' if key == 'hypertension' else 'categorical' if key == 'delivery_mode' else 'ordinal')} | {'nominal' if key != 'anxiety_level' else 'ordinal'} |" for key,label in dataset.get("extra_labels",{}).items()],
        f"**Generation seed:** {dataset['seed']} (retain this seed to reproduce the dataset).",
        "", "## Simulated dataset", "", _dataset_table(dataset)]
    if dataset["missing_cells"]: lines += ["", f"**Missing observations:** {len(dataset['missing_cells'])} intentionally missing cell(s); shown as —. Correlations use complete pairs only."]
    lines += ["", "## Research hypotheses", "- H₀: There is no population association between the two variables (ρ = 0).",
        "- H₁: There is a population association between the two variables (ρ ≠ 0).",
        "", "## Statistical methods and justification",
        "- **Pearson:** linear association between quantitative variables; assess linearity, influential outliers and approximate bivariate normality for conventional inference.",
        "- **Spearman:** rank-based assessment of monotonic association; average ranks are assigned to ties.",
        "- **Kendall tau-b:** supplementary rank association that accounts for tied pairs.",
        "- All p-values are two-sided. Correlation does not establish causation.",
        "", "## Pearson correlation: formula and complete calculation", "",
        r"\[ r=\frac{\sum (X_i-\bar X)(Y_i-\bar Y)}{\sqrt{\sum(X_i-\bar X)^2\sum(Y_i-\bar Y)^2}} \]",
        "", f"Mean of X ({xspec[0]}) = {_fmt(result['x_mean'])}; mean of Y ({yspec[0]}) = {_fmt(result['y_mean'])}.",
        "", "| Participant | X | Y | X − X̄ | Y − Ȳ | (X − X̄)² | (Y − Ȳ)² | (X − X̄)(Y − Ȳ) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in result["pearson_rows"]:
        lines.append("| {id} | {x:.2f} | {y:.2f} | {dx:.4f} | {dy:.4f} | {dx2:.4f} | {dy2:.4f} | {cross:.4f} |".format(**row))
    lines += ["", f"Σ(X − X̄)² = {_fmt(result['sum_x2'],6)}.",
        f"Σ(Y − Ȳ)² = {_fmt(result['sum_y2'],6)}.", f"Σ[(X − X̄)(Y − Ȳ)] = {_fmt(result['sum_cross'],6)}.",
        "", r"\[ r=\frac{"+_fmt(result["sum_cross"],6)+r"}{\sqrt{"+_fmt(result["sum_x2"],6)+r"\times "+_fmt(result["sum_y2"],6)+r"}}="+_fmt(result["pearson"],6)+r" \]",
        "", f"Manual arithmetic verification: r = {_fmt(result['pearson_manual'],8)}; scipy.stats.pearsonr = {_fmt(result['pearson'],8)}.",
        f"Degrees of freedom = n − 2 = {n} − 2 = {df}.",
        f"95% confidence interval for Pearson r = [{_fmt(result['pearson_ci95'][0])}, {_fmt(result['pearson_ci95'][1])}].",
        "", "## Spearman rank correlation: formula and complete calculation", "",
        r"\[ \rho=1-\frac{6\sum d_i^2}{n(n^2-1)} \]", ""]
    if result["has_ties"]:
        lines.append("Tied observations were detected. Average ranks were assigned and Spearman was calculated as the Pearson correlation between the ranked variables; the simplified no-ties formula above was not used.")
    else: lines.append("No tied values were detected; the simplified rank-difference identity is applicable.")
    lines += ["", "| Participant | X | Y | Rank X | Rank Y | d = Rank X − Rank Y | d² |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in result["rank_rows"]:
        lines.append("| {id} | {x:.2f} | {y:.2f} | {rx:.1f} | {ry:.1f} | {d:.1f} | {d2:.1f} |".format(**row))
    lines += ["", f"Σd² = {_fmt(result['sum_d2'],4)}.",
        (f"With no ties, ρ = 1 − [6 × {_fmt(result['sum_d2'],4)}] / [{n} × ({n}² − 1)] = {_fmt(result['spearman'],6)}."
         if not result["has_ties"] else
         f"With ties, use Pearson correlation on average ranks: rank means = {_fmt(result['rank_mean_x'])} and {_fmt(result['rank_mean_y'])}; Σ(Rx − mean Rx)² = {_fmt(result['rank_sum_x2'],6)}, Σ(Ry − mean Ry)² = {_fmt(result['rank_sum_y2'],6)}, Σ[(Rx − mean Rx)(Ry − mean Ry)] = {_fmt(result['rank_sum_cross'],6)}; verified ρ = {_fmt(result['spearman_manual'],6)}."),
        f"Spearman ρ = {_fmt(result['spearman'],6)}; two-sided p-value = {_p(result['spearman_p'])}.",
        "", "## Comparison of results", "",
        "| Statistical method | Coefficient | P-value | Interpretation |", "| --- | ---: | ---: | --- |",
        f"| Pearson | {_fmt(result['pearson'])} | {_p(result['pearson_p'])} | {_strength(result['pearson'])} (linear) |",
        f"| Spearman | {_fmt(result['spearman'])} | {_p(result['spearman_p'])} | {_strength(result['spearman'])} (monotonic) |",
        f"| Kendall tau-b | {_fmt(result['kendall'])} | {_p(result['kendall_p'])} | Tie-adjusted rank concordance |",
        "",
        f"At α = 0.05, Pearson is {'statistically significant' if result['pearson_p'] < .05 else 'not statistically significant'} and Spearman is {'statistically significant' if result['spearman_p'] < .05 else 'not statistically significant'}.",
        "Strength labels are rough descriptive conventions; cut-offs vary across disciplines and research contexts. Interpret coefficients, confidence intervals and biomedical relevance rather than applying a universal threshold.",
        "", f"**Pearson:** {_strength(result['pearson'])}; 95% CI [{_fmt(result['pearson_ci95'][0],3)}, {_fmt(result['pearson_ci95'][1],3)}].",
        f"**Spearman:** {_strength(result['spearman'])}. It can differ from Pearson because ranks preserve ordering but not raw distances.",
        "**Statistical versus clinical importance:** A small p-value does not establish clinical importance; consider effect size, confidence interval and context.",
        "**Biomedical interpretation:** These simulated observations are for teaching only and cannot support conclusions about pregnant women, newborns or the Malawi population.",
        "**Limitations:** Synthetic observations are not collected data; p-values are conditional on this simulated sample; confounding, temporal order and causation are not established.",
        "", "## Verified scatter plot", "", chr(96)*3+"chart",
        json.dumps({"type":"scatter","title":f"Simulated {xspec[0]} and {yspec[0]}",
            "datasets":[{"label":"Simulated participants","data":[{"x":float(a),"y":float(b)} for a,b in zip(result["x"],result["y"])]},
            {"label":"Pearson least-squares regression line","data":[
                {"x":float(min(result["x"])),"y":float(np.polyval(np.polyfit(result["x"],result["y"],1),min(result["x"])))},
                {"x":float(max(result["x"])),"y":float(np.polyval(np.polyfit(result["x"],result["y"],1),max(result["x"])))}]}]},ensure_ascii=False),
        chr(96)*3]
    matrix_keys=[key for key in dataset["variables"] if VARIABLES[key][2] in ("continuous","count")]
    if len(matrix_keys) >= 2:
        matrix_labels=[VARIABLES[key][0] for key in matrix_keys]
        lines += ["", "## Pairwise Pearson correlation matrix (pairwise complete observations)", "",
                  "| Variable | "+" | ".join(matrix_labels)+" |",
                  "| --- | "+" | ".join("---:" for _ in matrix_labels)+" |"]
        for left in matrix_keys:
            cells=[]
            for right in matrix_keys:
                pairs=[(float(a),float(b)) for a,b in zip(dataset["columns"][left],dataset["columns"][right])
                       if a is not None and b is not None]
                if left == right and len(pairs) >= 1:
                    cells.append(f"1.000 (n={len(pairs)})")
                elif len(pairs) >= 3 and len({p[0] for p in pairs}) > 1 and len({p[1] for p in pairs}) > 1:
                    cells.append(f"{stats.pearsonr([p[0] for p in pairs],[p[1] for p in pairs]).statistic:.3f} (n={len(pairs)})")
                else:
                    cells.append("NE")
            lines.append("| "+VARIABLES[left][0]+" | "+" | ".join(cells)+" |")
    return "\n".join(lines)

def handle_turn(message: str, *, user_id: str, conversation_id: str, memory_module) -> tuple[str | None, str]:
    generate=bool(re.search(r"\b(?:generate|create|simulate|produce)\b.*\b(?:simulated\s+)?(?:data|dataset|cohort|participants?|women|patients?)\b|\bsimulated\s+(?:data|dataset)\b",message,re.I))
    if generate:
        dataset=generate_dataset(message,user_id=user_id,conversation_id=conversation_id)
        memory_module.save_simulated_dataset(user_id,conversation_id,dataset)
        return render_dataset(dataset),"ACTIVE SIMULATED DATASET (synthetic only): "+json.dumps(dataset,ensure_ascii=False)[:12000]
    dataset=memory_module.get_simulated_dataset(user_id,conversation_id)
    if not dataset: return None,""
    try:
        context_payload={"dataset":dataset,"verified_correlation_results":analyse_correlation(dataset)}
    except Exception as exc:
        context_payload={"dataset":dataset,"analysis_limitation":str(exc)}
    context="ACTIVE SIMULATED DATASET AND COMPUTED RESULTS (reuse these exact observations unless the user asks for a new dataset): "+json.dumps(context_payload,ensure_ascii=False)[:12000]
    if re.search(r"\b(?:make|change|set)\b.*\b(?:correlat\w*|association)\b",message,re.I):
        if "maternal_age" in dataset.get("columns",{}) and "birth_weight" in dataset.get("columns",{}):
            rng=np.random.default_rng(secrets.randbits(32))
            age=np.asarray(dataset["columns"]["maternal_age"],dtype=float)
            z=(age-age.mean())/(age.std() or 1)
            target=-.45 if re.search(r"negative",message,re.I) else .20
            combined=target*z+math.sqrt(1-target**2)*rng.normal(0,1,len(z))
            combined=(combined-combined.mean())/(combined.std() or 1)
            dataset["columns"]["birth_weight"]=np.round(np.clip(3.15+.46*combined,1,5.2),2).tolist()
            for index,row in enumerate(dataset["participants"]):
                row["Birth weight"]=dataset["columns"]["birth_weight"][index]
            dataset["seed"]=secrets.randbits(32)
            memory_module.save_simulated_dataset(user_id,conversation_id,dataset)
            return render_dataset(dataset),context
    if re.search(r"\b(?:show|give|provide)\b.*\bpython\s+code\b",message,re.I):
        result=analyse_correlation(dataset)
        code=("import numpy as np\nfrom scipy import stats\n\n"
              f"x = {result['x']!r}\ny = {result['y']!r}\n"
              "pearson = stats.pearsonr(x, y)\nspearman = stats.spearmanr(x, y)\n"
              "print(pearson)\nprint(spearman)\n")
        ticks=chr(96)*3
        return "The following Python code reproduces the correlation calculations for the saved complete pairs in this simulated dataset:\n\n"+ticks+"python\n"+code+ticks,context
    if re.search(r"\b(?:introduce|add|include)\b.*\bmissing\b",message,re.I):
        rng=np.random.default_rng(secrets.randbits(32))
        numeric=list(dataset.get("variables",[]))
        count_match=re.search(r"\b(\d{1,3})\s+missing\b",message,re.I)
        pct_match=re.search(r"\b(\d{1,3})\s*%\s+missing\b",message,re.I)
        count=int(count_match.group(1)) if count_match else (round(dataset["n_requested"]*min(100,int(pct_match.group(1)))/100) if pct_match else max(1,round(dataset["n_requested"]*.05)))
        count=min(count,dataset["n_requested"]*len(numeric))
        cells=[]
        for pos in rng.choice(dataset["n_requested"]*len(numeric),size=count,replace=False):
            row,col=divmod(int(pos),len(numeric)); key=numeric[col]
            dataset["columns"][key][row]=None
            cells.append({"participant_id":f"P{row+1:02d}","variable":key})
        dataset["missing_cells"]=dataset.get("missing_cells",[])+cells
        memory_module.save_simulated_dataset(user_id,conversation_id,dataset)
        return render_dataset(dataset),context
    if re.search(r"\b(?:calculate|compute|recalculate|show|display|compare|work out)\b.*\b(?:correlation|pearson|spearman|kendall|association|calculation|coefficients?)\b|\bmanual calculation\b|\bshow.*calculations?\b",message,re.I):
        try: return render_dataset(dataset),context
        except Exception as exc: return "I could not calculate the requested correlation from the saved simulated dataset: "+str(exc),context
    return None,context
