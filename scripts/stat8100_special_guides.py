Q5A_SPECIAL_GUIDE_HTML = r'''<section class="card-section paired-special-guide" id="q5a-special-guide">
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
