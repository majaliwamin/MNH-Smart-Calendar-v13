(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };

  var selectorAdvice = {
    compare: function (outcome, design) {
      if (outcome === "continuous") {
        if (design === "paired") return "<strong>Paired t-test</strong> for the mean within-person change when difference scores are reasonably well behaved; consider the <strong>Wilcoxon signed-rank test</strong> when appropriate. Example: BP at booking versus 36 weeks in the same women.";
        if (design === "independent2") return "<strong>Welch independent-samples t-test</strong> for a difference in means between two independent groups; consider <strong>Mann–Whitney U</strong> for an ordinal or distribution/rank comparison. Check the estimand and distribution before choosing.";
        if (design === "independent3") return "<strong>One-way ANOVA</strong> (or Welch ANOVA if variances differ) for means across 3+ independent groups; consider <strong>Kruskal–Wallis</strong> for a rank-based comparison. Follow a significant omnibus test with suitable post-hoc comparisons.";
        return "Specify whether groups are paired or independent and how many groups are being compared. For repeated measurements at 3+ time points, consider repeated-measures ANOVA or a suitable mixed-effects model.";
      }
      if (outcome === "binary" || outcome === "categorical") return "<strong>Chi-square test</strong> for association or distribution across groups when expected counts are adequate; use <strong>Fisher's exact test</strong> for small 2×2 tables when appropriate. For adjusted comparisons, consider logistic or multinomial regression.";
      if (outcome === "ordinal") {
        if (design === "paired") return "<strong>Wilcoxon signed-rank</strong> for paired ordinal measurements, or an ordinal repeated-measures model for more complex designs.";
        if (design === "independent3") return "<strong>Kruskal–Wallis</strong> for 3+ independent groups; consider an ordinal regression model when adjustment is needed.";
        return "<strong>Mann–Whitney U</strong> for two independent groups; for paired observations, use Wilcoxon signed-rank. State whether you are comparing distributions or a location shift.";
      }
      return "Choose a method based on the outcome scale and group structure. Count outcomes may need Poisson/negative-binomial models; time-to-event outcomes need survival methods.";
    },
    associate: function (outcome, design) {
      if (design === "twonumeric") return "<strong>Pearson correlation</strong> for an approximately linear relationship between two numerical variables; <strong>Spearman correlation</strong> for a monotonic rank relationship or ordinal measurements. Inspect a scatterplot first.";
      if (design === "twoordinal") return "<strong>Spearman rank correlation</strong> (or Kendall's tau) for association between two ordered variables. Account for tied ranks and the study design.";
      if (design === "twocategorical") return "<strong>Chi-square test of independence</strong> when expected counts are adequate, or <strong>Fisher's exact test</strong> for sparse 2×2 tables. Consider effect measures such as risk ratio or odds ratio when the design supports them.";
      return "For one continuous and one binary variable, consider a point-biserial correlation or an equivalent two-group comparison. For clustered/repeated data, use a method that accounts for dependence.";
    },
    predict: function (outcome, design) {
      if (outcome === "continuous") return "<strong>Linear regression</strong> for a continuous outcome. Check linearity, residual behaviour, variance, influential observations and independence; use multiple regression for adjusted associations.";
      if (outcome === "binary") return "<strong>Logistic regression</strong> for a binary outcome such as preterm birth (yes/no). Check model fit, functional form of continuous predictors, events per parameter and possible separation.";
      if (outcome === "count") return "<strong>Poisson regression</strong> for counts when its assumptions are reasonable; consider <strong>negative-binomial regression</strong> for over-dispersed counts. Include an offset when person-time or exposure differs.";
      if (outcome === "time") return "<strong>Cox proportional hazards regression</strong> for time-to-event outcomes with censoring, after assessing proportional-hazards assumptions.";
      if (outcome === "categorical") return "<strong>Multinomial logistic regression</strong> for a nominal outcome with 3+ categories, or ordinal logistic regression for ordered categories.";
      return "For ordinal outcomes, consider ordinal logistic regression if its assumptions are reasonable. If categories are nominal, use multinomial logistic regression.";
    },
    survival: function () {
      return "<strong>Kaplan–Meier curves</strong> describe event-free survival over time; use a <strong>log-rank test</strong> for an unadjusted comparison between groups. Use <strong>Cox regression</strong> for adjusted hazard ratios, and assess the proportional-hazards assumption. Censoring must be handled correctly.";
    }
  };

  function updateSelector() {
    var aim = $("selector-aim").value;
    var outcome = $("selector-outcome").value;
    var design = $("selector-design").value;
    var message = aim === "survival" ? selectorAdvice.survival() : selectorAdvice[aim](outcome, design);
    $("selector-result").innerHTML = "<strong>Suggested approach:</strong> " + message +
      "<br><br><strong>Before finalising:</strong> confirm the outcome and predictor definitions, independence or clustering, missing-data plan, sample size, model assumptions and the effect measure that answers your research question.";
  }

  var datasets = {
    maternal: {
      filename: "maternal_health_practice.csv",
      headers: ["participant_id","booking_bmi","booking_systolic_bp_mmhg","gestational_age_weeks","birth_weight_g"],
      rows: [
        ["M001",19.0,105,38,2850],["M002",22.0,110,39,3100],["M003",25.0,118,37,2750],
        ["M004",29.0,125,40,3350],["M005",33.0,135,36,2600],["M006",24.0,116,39,3200],
        ["M007",27.0,121,38,3000],["M008",21.0,108,40,3450],["M009",31.0,130,37,2900],
        ["M010",26.0,119,39,3150]
      ]
    },
    clinical: {
      filename: "clinical_nursing_practice.csv",
      headers: ["patient_id","pain_score_0_10","intervention_count","satisfaction_score_1_5"],
      rows: [
        ["P001",2,1,5],["P002",4,2,4],["P003",5,4,4],["P004",8,6,3],["P005",10,9,2],
        ["P006",3,2,5],["P007",6,4,3],["P008",7,5,3],["P009",1,1,5],["P010",9,8,2]
      ]
    },
    microbiology: {
      filename: "microbiology_practice.csv",
      headers: ["isolate_id","antibiotic_concentration_ug_ml","optical_density"],
      rows: [
        ["I001",0.5,1.20],["I002",1,1.05],["I003",2,0.80],["I004",4,0.50],["I005",8,0.20],
        ["I006",0.5,1.15],["I007",1,1.00],["I008",2,0.76],["I009",4,0.47],["I010",8,0.18]
      ]
    },
    seminars: {
      filename: "seminar_research_quality.csv",
      headers: ["student_id","seminars_attended_12_months","research_quality_score_percent"],
      rows: [
        ["S001",1,42],["S002",2,48],["S003",2,55],["S004",3,57],["S005",4,65],
        ["S006",5,68],["S007",5,74],["S008",6,78],["S009",8,85],["S010",10,92]
      ]
    }
  };

  function csvCell(value) {
    var text = String(value == null ? "" : value);
    return /[",\r\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
  }
  function downloadDataset(key) {
    var dataset = datasets[key];
    if (!dataset) return;
    var csv = [dataset.headers].concat(dataset.rows).map(function (row) {
      return row.map(csvCell).join(",");
    }).join("\r\n");
    var blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var link = document.createElement("a");
    link.href = url;
    link.download = dataset.filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }

  function updateEstimateLabel() {
    var method = $("interpretation-method").value;
    var labels = {
      pearson: "Pearson correlation coefficient (r)",
      spearman: "Spearman correlation coefficient (rho)",
      chi: "Chi-square test statistic",
      difference: "Estimated difference (in outcome units)",
      regression: "Estimated regression coefficient (slope)"
    };
    $("interpretation-estimate-label").childNodes[0].nodeValue = labels[method] + " ";
    $("interpretation-estimate").placeholder = method === "pearson" ? "e.g. 0.72" :
      method === "spearman" ? "e.g. -0.64" : method === "chi" ? "e.g. 8.45" : "e.g. 3.2";
  }

  function generateInterpretation() {
    var method = $("interpretation-method").value;
    var estimate = Number($("interpretation-estimate").value);
    var p = Number($("interpretation-p").value);
    var n = $("interpretation-n").value.trim();
    var context = $("interpretation-context").value.trim() || "the variables under study";
    var ci = $("interpretation-ci").value.trim();
    var output = $("interpretation-output");
    if ($("interpretation-estimate").value.trim() === "" || $("interpretation-p").value.trim() === "" ||
        !Number.isFinite(estimate) || !Number.isFinite(p) || p < 0 || p > 1) {
      output.textContent = "Enter a valid estimate/statistic and a p-value between 0 and 1.";
      return;
    }
    if ((method === "pearson" || method === "spearman") && (estimate < -1 || estimate > 1)) {
      output.textContent = "A correlation coefficient must be between −1 and +1.";
      return;
    }
    var significant = p < 0.05;
    var pText = p < 0.001 ? "p < 0.001" : "p = " + p.toFixed(3);
    var sampleText = n ? " (n = " + n + ")" : "";
    var ciText = ci ? " The 95% confidence interval was " + ci + "." : "";
    var statement = "";
    if (method === "pearson" || method === "spearman") {
      var direction = estimate > 0 ? "positive" : estimate < 0 ? "negative" : "no observed";
      var kind = method === "pearson" ? "linear correlation" : "monotonic rank correlation";
      statement = "There was a " + direction + " " + kind + " between " + context +
        " (coefficient = " + estimate.toFixed(3) + sampleText + "; " + pText + "). " +
        (significant ? "The result provides statistical evidence against a zero population correlation at the 5% level." :
        "The result does not provide sufficient evidence against a zero population correlation at the 5% level; this does not prove that no relationship exists.");
    } else if (method === "chi") {
      statement = "The chi-square test for " + context + " gave χ² = " + estimate.toFixed(3) +
        sampleText + " (" + pText + "). " +
        (significant ? "There is evidence of an association between the categorical variables." :
        "There is insufficient evidence of an association between the categorical variables at the 5% level.");
    } else if (method === "difference") {
      statement = "The estimated difference for " + context + " was " + estimate.toFixed(3) +
        " outcome units" + sampleText + " (" + pText + "). " +
        (significant ? "The difference is statistically significant at the 5% level." :
        "The difference is not statistically significant at the 5% level.");
    } else {
      statement = "The estimated regression coefficient for " + context + " was " + estimate.toFixed(3) +
        sampleText + " (" + pText + "). " +
        (significant ? "The coefficient is statistically significant at the 5% level." :
        "The coefficient is not statistically significant at the 5% level.") +
        " Interpret its direction and size in the outcome's original units and in light of the model and adjustment set.";
    }
    output.textContent = statement + ciText +
      " Statistical significance does not by itself establish causation or clinical importance. Confirm that the estimate, confidence interval and p-value come from the same model and that the test assumptions are reasonable.";
  }

  function bind() {
    ["selector-aim","selector-outcome","selector-design"].forEach(function (id) {
      $(id).addEventListener("change", updateSelector);
    });
    document.querySelectorAll(".dataset-download").forEach(function (button) {
      button.addEventListener("click", function () { downloadDataset(button.dataset.dataset); });
    });
    $("interpretation-method").addEventListener("change", updateEstimateLabel);
    $("generate-interpretation").addEventListener("click", generateInterpretation);
    updateSelector();
    updateEstimateLabel();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bind);
  else bind();
}());