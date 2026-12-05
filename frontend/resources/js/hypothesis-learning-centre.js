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


  function bindUnderstandingChecks() {
    document.querySelectorAll("[data-check-understanding]").forEach(function(button){
      button.addEventListener("click",function(){
        var id=button.getAttribute("data-check-understanding");
        var card=document.querySelector('[data-question="'+id+'"]');
        if(!card)return;
        var selected=card.querySelector('input[type="radio"]:checked');
        var result=card.querySelector(".understanding-result");
        if(!selected){result.textContent="Please select one option before checking your answer.";result.hidden=false;return;}
        var correct={q1:"b",q2:"c",q3:"a",q4:"b"}[id];
        card.querySelectorAll(".understanding-option").forEach(function(label){
          var input=label.querySelector('input[type="radio"]');
          var feedback=label.querySelector(".option-feedback");
          label.classList.toggle("correct",input.value===correct);
          label.classList.toggle("incorrect",input.checked&&input.value!==correct);
          if(feedback)feedback.hidden=false;
        });
        result.textContent=selected.value===correct?"Correct. Review the explanation shown for each option.":"Not quite. The correct option is highlighted; review the explanation for each option.";
        result.hidden=false;
        card.querySelectorAll('input[type="radio"]').forEach(function(input){input.disabled=true;});
        button.disabled=true;button.textContent="Answer checked";
      });
    });
  }

  function copyText(text,button) {
    var original=button.textContent;
    function done(){button.textContent="Copied";setTimeout(function(){button.textContent=original;},1400);}
    function fallback(){
      var field=document.createElement("textarea");field.value=text;field.setAttribute("readonly","");
      field.style.position="fixed";field.style.opacity="0";document.body.appendChild(field);field.select();
      try{if(document.execCommand("copy"))done();else button.textContent="Copy failed";}
      catch(e){button.textContent="Copy failed";}
      document.body.removeChild(field);
    }
    if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(text).then(done).catch(fallback);}else fallback();
  }

  function addCopyControls() {
    document.querySelectorAll("pre").forEach(function(pre){
      if(pre.dataset.copyReady==="1")return;
      pre.dataset.copyReady="1";
      var button=document.createElement("button");button.type="button";button.className="copy-code-btn";button.textContent="Copy code";
      button.setAttribute("aria-label","Copy this code block");
      var head=pre.closest(".code-wrap")&&pre.closest(".code-wrap").querySelector(".code-head");
      if(head)head.appendChild(button);else pre.parentNode.insertBefore(button,pre);
      button.addEventListener("click",function(){copyText(pre.innerText||pre.textContent,button);});
    });
    document.querySelectorAll("code:not(pre code)").forEach(function(code){
      if(code.dataset.copyReady==="1")return;
      code.dataset.copyReady="1";var button=document.createElement("button");button.type="button";button.className="copy-inline-btn";button.textContent="Copy";
      button.setAttribute("aria-label","Copy snippet: "+code.textContent.slice(0,80));
      code.insertAdjacentElement("afterend",button);
      button.addEventListener("click",function(){copyText(code.textContent,button);});
    });
  }

  // Read Aloud uses the browser's built-in speech engine; no audio is sent to a server.
  function initReadAloud() {
    if (window.__mnhReadAloudReady) return;
    window.__mnhReadAloudReady = true;
    var synth = window.speechSynthesis;
    var header = document.querySelector("header.top");
    var main = document.querySelector("main");
    if (!header || !main) return;
    var toolbar = document.createElement("div");
    toolbar.className = "read-aloud-toolbar";
    toolbar.setAttribute("role", "region");
    toolbar.setAttribute("aria-label", "Read aloud controls");
    toolbar.innerHTML =
      '<div class="read-aloud-actions">' +
      '<button type="button" class="act" data-tts="read">▶ Read page</button>' +
      '<button type="button" class="tts-secondary" data-tts="pause">Pause</button>' +
      '<button type="button" class="tts-secondary" data-tts="resume">Resume</button>' +
      '<button type="button" class="tts-secondary" data-tts="stop">Stop</button>' +
      '</div><label class="tts-setting">Voice <select data-tts="voice" aria-label="Speech voice"><option value="">System default</option></select></label>' +
      '<label class="tts-setting">Speed <select data-tts="rate" aria-label="Reading speed">' +
      '<option value="0.8">0.8×</option><option value="0.9">0.9×</option><option value="1" selected>1×</option><option value="1.1">1.1×</option><option value="1.2">1.2×</option><option value="1.3">1.3×</option></select></label>' +
      '<span class="tts-status" data-tts="status" role="status" aria-live="polite">Ready to read</span>';
    var heading = header.querySelector("h1");
    if (heading) heading.insertAdjacentElement("afterend", toolbar);
    else header.appendChild(toolbar);

    if (!synth || typeof window.SpeechSynthesisUtterance !== "function") {
      toolbar.querySelector('[data-tts="status"]').textContent = "Read aloud is not supported by this browser.";
      toolbar.querySelectorAll("button,select").forEach(function(el){el.disabled=true;});
      return;
    }
    var voiceSelect=toolbar.querySelector('[data-tts="voice"]');
    var rateSelect=toolbar.querySelector('[data-tts="rate"]');
    var status=toolbar.querySelector('[data-tts="status"]');
    var queue=[], playing=false, token=0;
    function loadVoices() {
      var selected=voiceSelect.value, voices=synth.getVoices();
      // The Web Speech API does not expose voice gender. These name lists are
      // best-effort matches; Google-provided voices are preferred when present.
      var regions=[
        {code:"BR",pattern:/^en-(GB|UK)(-|$)/i},
        {code:"US",pattern:/^en-US(-|$)/i},
        {code:"IN",pattern:/^en-IN(-|$)/i}
      ];
      var genders=[
        {code:"F",names:/\\b(sonia|libby|hazel|susan|kate|serena|amy|emma|martha|charlotte|aria|jenny|michelle|ava|ana|sarah|samantha|victoria|zira|allison|joanna|kendra|kimberly|salli|ivy|neerja|aditi|raveena|veena|heera|swara|kavya|ananya|aarohi|pooja|priya|google uk english female|google us english( female)?)\\b/i},
        {code:"M",names:/\\b(ryan|guy|davis|tony|andrew|brian|christopher|eric|roger|thomas|george|arthur|oliver|liam|daniel|james|prabhat|rishi|madhur|hemant|rahul|arjun|kabir|amit|rohan|aditya|google uk english male|google us english male)\\b/i}
      ];
      voiceSelect.innerHTML="";
      var available=0, defaultValue="";
      regions.forEach(function(region){
        genders.forEach(function(gender){
          var matches=voices.map(function(voice,index){return {voice:voice,index:index};})
            .filter(function(item){
              return region.pattern.test(item.voice.lang||"") && gender.names.test(item.voice.name||"");
            })
            .sort(function(a,b){
              var aGoogle=/google/i.test(a.voice.name||"")?1:0;
              var bGoogle=/google/i.test(b.voice.name||"")?1:0;
              return bGoogle-aGoogle || Number(b.voice.default)-Number(a.voice.default);
            });
          if(matches.length){
            var item=matches[0], option=document.createElement("option");
            option.value=String(item.index);
            option.textContent=region.code+" ("+gender.code+")";
            voiceSelect.appendChild(option);
            available++;
            if(region.code==="US"&&gender.code==="F")defaultValue=option.value;
          }
        });
      });
      if(selected && Array.prototype.some.call(voiceSelect.options,function(option){return option.value===selected;})){
        voiceSelect.value=selected;
      }else if(defaultValue!==""){
        voiceSelect.value=defaultValue;
      }else if(voiceSelect.options.length){
        voiceSelect.selectedIndex=0;
      }
      if(!voices.length)status.textContent="Waiting for voices provided by your browser or operating system.";
      else status.textContent=available+" matching voices available. US (F) is the default when available; voice availability depends on your browser and device.";
    }
    loadVoices();
    if(typeof synth.addEventListener==="function")synth.addEventListener("voiceschanged",loadVoices);
    else synth.onvoiceschanged=loadVoices;

    function cleanText(root) {
      var clone=root.cloneNode(true);
      clone.querySelectorAll("button,select,input,textarea,script,style,.read-aloud-toolbar,.read-section-btn,.copy-code-btn,.copy-inline-btn,[aria-hidden='true']").forEach(function(el){el.remove();});
      var textValue=(clone.innerText||clone.textContent||"").replace(/\s+/g," ").trim();
      var replacements=[
        [/χ²/g,"chi squared"],[/χ/g,"chi"],[/²/g," squared"],[/³/g," cubed"],
        [/α/g," alpha "],[/β/g," beta "],[/μ/g," mu "],[/σ/g," sigma "],[/ρ/g," rho "],
        [/Φ/g," phi "],[/π/g," pi "],[/≤/g," less than or equal to "],[/≥/g," greater than or equal to "],
        [/≠/g," not equal to "],[/≈/g," approximately "],[/±/g," plus or minus "],[/→/g," leads to "],
        [/∑/g," sum "],[/√/g," square root of "],[/∞/g," infinity "],[/H₀/g," H zero "],[/H₁/g," H one "]
      ];
      replacements.forEach(function(pair){textValue=textValue.replace(pair[0],pair[1]);});
      return textValue.replace(/\s+/g," ").trim();
    }
    function makeChunks(textValue) {
      var sentences=textValue.match(/[^.!?;]+[.!?;]?/g)||[textValue], chunks=[], current="";
      sentences.forEach(function(sentence){
        sentence=sentence.trim(); if(!sentence)return;
        while(sentence.length>220){
          var cut=sentence.lastIndexOf(" ",220);if(cut<80)cut=220;
          var part=sentence.slice(0,cut).trim();if(part)chunks.push(part);
          sentence=sentence.slice(cut).trim();
        }
        if((current+" "+sentence).trim().length>220){if(current)chunks.push(current);current=sentence;}
        else current=(current+" "+sentence).trim();
      });
      if(current)chunks.push(current);
      return chunks;
    }
    function speakNext(runToken) {
      if(runToken!==token)return;
      if(!queue.length){playing=false;status.textContent="Finished reading";return;}
      var phrase=queue.shift(),utterance=new SpeechSynthesisUtterance(phrase);
      utterance.rate=Number(rateSelect.value)||1;
      var voices=synth.getVoices(),voiceIndex=voiceSelect.value;
      if(voiceIndex!==""&&voices[Number(voiceIndex)])utterance.voice=voices[Number(voiceIndex)];
      utterance.onend=function(){speakNext(runToken);};
      utterance.onerror=function(event){
        if(runToken!==token)return;
        playing=false;queue=[];status.textContent=event.error==="canceled"?"Reading stopped":"Unable to read this text. Try another voice.";
      };
      synth.speak(utterance);
    }
    function startReading(textValue) {
      if(!textValue){status.textContent="There is no readable text in this selection.";return;}
      token++;var thisToken=token;
      synth.cancel();queue=makeChunks(textValue);playing=true;
      status.textContent="Reading…";speakNext(thisToken);
    }
    function selectedText() {
      var selection=window.getSelection();
      if(!selection||selection.isCollapsed||!selection.toString().trim())return "";
      var node=selection.anchorNode;
      if(node&&main.contains(node.nodeType===1?node:node.parentNode))return selection.toString().trim();
      return "";
    }
    toolbar.querySelector('[data-tts="read"]').addEventListener("click",function(){
      var selected=selectedText();
      if(selected)startReading(selected);
      else startReading(cleanText(main));
    });
    toolbar.querySelector('[data-tts="pause"]').addEventListener("click",function(){
      if(synth.speaking&&!synth.paused){synth.pause();status.textContent="Paused";}
    });
    toolbar.querySelector('[data-tts="resume"]').addEventListener("click",function(){
      if(synth.paused){synth.resume();status.textContent="Reading…";}
    });
    toolbar.querySelector('[data-tts="stop"]').addEventListener("click",function(){
      token++;queue=[];playing=false;synth.cancel();status.textContent="Stopped";
    });
    main.querySelectorAll("section.panel").forEach(function(section){
      var title=section.querySelector(":scope > h2");
      if(!title||title.querySelector(".read-section-btn"))return;
      var button=document.createElement("button");
      button.type="button";button.className="read-section-btn tts-secondary";
      button.textContent="▶ Read section";button.setAttribute("aria-label","Read "+title.textContent.trim());
      button.addEventListener("click",function(){startReading(cleanText(section));});
      title.appendChild(button);
    });
  }

  function bind() {
    initReadAloud();
    bindUnderstandingChecks();
    ["selector-aim","selector-outcome","selector-design"].forEach(function (id) {
      $(id).addEventListener("change", updateSelector);
    });
    document.querySelectorAll(".dataset-download").forEach(function (button) {
      button.addEventListener("click", function () { downloadDataset(button.dataset.dataset); });
    });
    $("interpretation-method").addEventListener("change", updateEstimateLabel);
    $("generate-interpretation").addEventListener("click", generateInterpretation);
    $("workbench-method").addEventListener("change", wbSetInputs);
    $("run-workbench").addEventListener("click", wbRun);
    $("load-workbench-example").addEventListener("click", wbLoadExample);
    $("clear-workbench").addEventListener("click", wbClear);
    addCopyControls();
    wbSetInputs();
    updateSelector();
    updateEstimateLabel();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bind);
  else bind();

  // Interactive analysis workbench: all calculations run locally in the browser.
  function wbParse(text) {
    var values = text.split(/[,;\s]+/).filter(Boolean).map(Number);
    if (values.some(function (v) { return !Number.isFinite(v); })) throw new Error("Use numbers separated by commas or spaces; do not include text in the data fields.");
    return values;
  }
  function wbMean(a) { return a.reduce(function (s,v) { return s+v; },0)/a.length; }
  function wbVariance(a) { var m=wbMean(a); return a.reduce(function(s,v){return s+(v-m)*(v-m);},0)/(a.length-1); }
  function wbRank(a) {
    var sorted=a.map(function(v,i){return {v:v,i:i};}).sort(function(x,y){return x.v-y.v;});
    var ranks=new Array(a.length),i=0;
    while(i<sorted.length){var k=i+1;while(k<sorted.length&&sorted[k].v===sorted[i].v)k++;
      var rank=(i+1+k)/2;for(var z=i;z<k;z++)ranks[sorted[z].i]=rank;i=k;}
    return ranks;
  }
  function wbCorr(x,y) {
    var mx=wbMean(x),my=wbMean(y),num=0,dx=0,dy=0;
    for(var i=0;i<x.length;i++){var a=x[i]-mx,b=y[i]-my;num+=a*b;dx+=a*a;dy+=b*b;}
    if(dx===0||dy===0)throw new Error("Correlation cannot be calculated when one variable has no variation.");
    return num/Math.sqrt(dx*dy);
  }
  function wbLogGamma(z) {
    var c=[676.5203681218851,-1259.1392167224028,771.3234287776531,-176.6150291621406,12.507343278686905,-0.13857109526572012,9.984369578019572e-6,1.5056327351493116e-7];
    if(z<0.5)return Math.log(Math.PI)-Math.log(Math.sin(Math.PI*z))-wbLogGamma(1-z);
    z-=1;var x=0.9999999999998099;for(var i=0;i<c.length;i++)x+=c[i]/(z+i+1);
    var t=z+c.length-0.5;return 0.5*Math.log(2*Math.PI)+(z+0.5)*Math.log(t)-t+Math.log(x);
  }
  function wbBetaCF(a,b,x) {
    var qab=a+b,qap=a+1,qam=a-1,c=1,d=1-qab*x/qap;
    if(Math.abs(d)<1e-30)d=1e-30;d=1/d;var h=d;
    for(var m=1;m<=200;m++){var m2=2*m,aa=m*(b-m)*x/((qam+m2)*(a+m2));d=1+aa*d;if(Math.abs(d)<1e-30)d=1e-30;c=1+aa/c;if(Math.abs(c)<1e-30)c=1e-30;d=1/d;h*=d*c;
      aa=-(a+m)*(qab+m)*x/((a+m2)*(qap+m2));d=1+aa*d;if(Math.abs(d)<1e-30)d=1e-30;c=1+aa/c;if(Math.abs(c)<1e-30)c=1e-30;d=1/d;var del=d*c;h*=del;if(Math.abs(del-1)<3e-14)break;}
    return h;
  }
  function wbBetaI(x,a,b) {
    if(x<=0)return 0;if(x>=1)return 1;
    var bt=Math.exp(wbLogGamma(a+b)-wbLogGamma(a)-wbLogGamma(b)+a*Math.log(x)+b*Math.log1p(-x));
    return x<(a+1)/(a+b+2)?bt*wbBetaCF(a,b,x)/a:1-bt*wbBetaCF(b,a,1-x)/b;
  }
  function wbTCdf(t,df) {
    var x=df/(df+t*t),ib=wbBetaI(x,df/2,0.5);
    return t>=0?1-0.5*ib:0.5*ib;
  }
  function wbTP(t,df) { return Math.min(1,Math.max(0,2*(1-wbTCdf(Math.abs(t),df)))); }
  function wbTQuantile(prob,df) {
    var lo=0,hi=100;for(var i=0;i<100;i++){var mid=(lo+hi)/2;if(wbTCdf(mid,df)<prob)lo=mid;else hi=mid;}return (lo+hi)/2;
  }
  function wbGammaP(a,x) {
    if(x<=0)return 0;
    var gln=wbLogGamma(a);
    if(x<a+1){var ap=a,sum=1/a,del=sum;for(var n=1;n<=500;n++){ap++;del*=x/ap;sum+=del;if(Math.abs(del)<Math.abs(sum)*1e-14)break;}return sum*Math.exp(-x+a*Math.log(x)-gln);}
    var b=x+1-a,c=1e30,d=1/b,h=d;
    for(var i=1;i<=500;i++){var an=-i*(i-a);b+=2;d=an*d+b;if(Math.abs(d)<1e-30)d=1e-30;c=b+an/c;if(Math.abs(c)<1e-30)c=1e-30;d=1/d;var delta=d*c;h*=delta;if(Math.abs(delta-1)<1e-14)break;}
    return 1-Math.exp(-x+a*Math.log(x)-gln)*h;
  }
  function wbFmt(x) { return Number.isFinite(x)?x.toFixed(4):"not estimable"; }
  function wbEscape(s) { return String(s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];}); }
  function wbReadout(items) {
    return '<div class="readout">'+items.map(function(item){return '<div><span>'+wbEscape(item[0])+'</span><strong>'+wbEscape(item[1])+'</strong></div>';}).join("")+'</div>';
  }
  function wbScatter(x,y,label) {
    var w=620,h=260,pad=38,xmin=Math.min.apply(null,x),xmax=Math.max.apply(null,x),ymin=Math.min.apply(null,y),ymax=Math.max.apply(null,y);
    if(xmin===xmax){xmin-=1;xmax+=1;}if(ymin===ymax){ymin-=1;ymax+=1;}
    var sx=function(v){return pad+(v-xmin)/(xmax-xmin)*(w-2*pad);};
    var sy=function(v){return h-pad-(v-ymin)/(ymax-ymin)*(h-2*pad);};
    var dots=x.map(function(v,i){return '<circle cx="'+sx(v).toFixed(1)+'" cy="'+sy(y[i]).toFixed(1)+'" r="4.5" fill="#2878b8"><title>'+wbEscape(v)+', '+wbEscape(y[i])+'</title></circle>';}).join("");
    return '<strong>'+wbEscape(label)+'</strong><svg viewBox="0 0 '+w+' '+h+'" role="img" aria-label="Scatter plot of entered values" style="width:100%;max-width:680px;height:auto;display:block"><path d="M'+pad+' '+pad+'V'+(h-pad)+'H'+(w-pad)+'" stroke="currentColor" fill="none"/>'+dots+'</svg><small class="muted">X: '+wbFmt(xmin)+' to '+wbFmt(xmax)+' · Y: '+wbFmt(ymin)+' to '+wbFmt(ymax)+'</small>';
  }
  function wbRun() {
    var method=$("workbench-method").value,output=$("workbench-output"),error=$("workbench-error"),plot=$("workbench-plot");
    error.hidden=true;plot.hidden=true;
    try {
      var resultHtml="",plotHtml="";
      if(method==="paired"){
        var a=wbParse($("wb-paired-a").value),b=wbParse($("wb-paired-b").value);
        if(a.length!==b.length||a.length<2)throw new Error("Enter the same number of paired observations in both boxes (at least two pairs).");
        var d=b.map(function(v,i){return v-a[i];}),n=d.length,mean=wbMean(d),sd=Math.sqrt(wbVariance(d)),se=sd/Math.sqrt(n),t=mean/se,df=n-1,p=wbTP(t,df),crit=wbTQuantile(.975,df);
        if(!Number.isFinite(t))throw new Error("The paired differences have no variability; the t statistic cannot be calculated.");
        resultHtml='<h3>Paired t-test results</h3>'+wbReadout([["Pairs (n)",n],["Mean difference (second − first)",wbFmt(mean)],["SD of differences",wbFmt(sd)],["t statistic",wbFmt(t)],["Degrees of freedom",df],["Two-sided p-value",p<.001?"< 0.001":wbFmt(p)],["95% CI for mean difference",wbFmt(mean-crit*se)+" to "+wbFmt(mean+crit*se)]])+'<p><strong>Interpretation:</strong> the estimated average within-participant change is '+wbFmt(mean)+' units. '+(p<.05?"There is evidence of a mean change at the 5% level.":"There is insufficient evidence of a mean change at the 5% level.")+' A non-significant result does not establish that the measurements are identical.</p><p class="muted">The paired t-test assumes independent participants and an approximately normal distribution of within-participant differences, especially important with small samples.</p>';
      } else if(method==="pearson"||method==="spearman"){
        var x=wbParse($("wb-corr-x").value),y=wbParse($("wb-corr-y").value);
        if(x.length!==y.length||x.length<4)throw new Error("Enter equal numbers of paired values (at least four pairs).");
        if(method==="spearman"){x=wbRank(x);y=wbRank(y);}
        var r=wbCorr(x,y),n=x.length,df=n-2,t=r*Math.sqrt(df/(1-r*r)),perfectSpearman=method==="spearman"&&Math.abs(r)===1,p=perfectSpearman?NaN:(Math.abs(r)===1?0:wbTP(t,df)),ciText="Not provided";
        var pLabel=perfectSpearman?"Not estimated — exact/permutation test required":p<.001?"< 0.001":wbFmt(p);
        var tLabel=perfectSpearman?"Not estimated for perfect rank correlation":wbFmt(t);
        if(method==="pearson"&&n>3&&Math.abs(r)<1){var z=.5*Math.log((1+r)/(1-r)),se=1/Math.sqrt(n-3);ciText=wbFmt(Math.tanh(z-1.96*se))+" to "+wbFmt(Math.tanh(z+1.96*se));}
        var inferenceText=perfectSpearman?"The sample shows a perfect rank correlation. This workbench does not estimate an exact p-value for perfect ranks; use an exact or permutation procedure before making a significance claim.":p<.05?"There is evidence against a zero correlation at the 5% level.":"There is insufficient evidence against a zero correlation at the 5% level.";
        resultHtml='<h3>'+(method==="pearson"?"Pearson correlation":"Spearman rank correlation")+' results</h3>'+wbReadout([["Paired observations (n)",n],[method==="pearson"?"Pearson r":"Spearman rho",wbFmt(r)],["Approximate t statistic",tLabel],["Degrees of freedom",df],["Two-sided p-value",pLabel],["95% CI",ciText]])+'<p><strong>Interpretation:</strong> the observed '+(method==="pearson"?"linear":"rank-based monotonic")+' association is '+(r>0?"positive":r<0?"negative":"zero")+'. '+inferenceText+' Correlation does not demonstrate causation.</p><p class="muted">'+(method==="spearman"?"The p-value approximation uses a t reference distribution for ranked data. For small samples, many ties or perfect rank correlation, use a dedicated statistical package for exact/permutation inference. No Spearman confidence interval is calculated here.":"The Fisher-transformation interval is an approximate confidence interval and is most suitable when observations are independent and the relationship is reasonably well behaved.")+'</p>';
        plotHtml=wbScatter(x,y,method==="pearson"?"Entered paired observations":"Ranked observations used for Spearman correlation");
      } else if(method==="chi"){
        var a=Number($("wb-chi-a").value),b=Number($("wb-chi-b").value),c=Number($("wb-chi-c").value),d=Number($("wb-chi-d").value);
        var vals=[a,b,c,d];if(vals.some(function(v){return !Number.isInteger(v)||v<0;}))throw new Error("All four cells must contain non-negative whole-number counts.");
        var n=a+b+c+d;if(n===0)throw new Error("The table total must be greater than zero.");
        var rows=[a+b,c+d],cols=[a+c,b+d],obs=[a,b,c,d],exp=[rows[0]*cols[0]/n,rows[0]*cols[1]/n,rows[1]*cols[0]/n,rows[1]*cols[1]/n];
        if(exp.some(function(v){return v===0;}))throw new Error("A row or column total is zero; the chi-square test cannot be calculated.");
        var chi=obs.reduce(function(s,v,i){return s+(v-exp[i])*(v-exp[i])/exp[i];},0),p=1-wbGammaP(.5,chi/2),v=Math.sqrt(chi/n);
        resultHtml='<h3>Pearson chi-square test results</h3>'+wbReadout([["Total observations",n],["Chi-square statistic",wbFmt(chi)],["Degrees of freedom",1],["Two-sided p-value",p<.001?"< 0.001":wbFmt(p)],["Cramér’s V (2×2)",wbFmt(v)],["Smallest expected count",wbFmt(Math.min.apply(null,exp))]])+'<p><strong>Interpretation:</strong> '+(p<.05?"There is evidence of an association":"There is insufficient evidence of an association")+' between the two categorical variables at the 5% level. Chi-square does not give the direction of association. Inspect row/column proportions and report a suitable effect measure.</p><p class="muted">This is the uncorrected Pearson chi-square statistic for a 2×2 table. If expected counts are small, consider Fisher’s exact test. Independence of observations is required.</p>';
        plotHtml='<strong>Expected frequencies</strong><div class="table-scroll"><table><tbody><tr><th></th><th>Outcome 1</th><th>Outcome 2</th></tr><tr><th>Group 1</th><td>'+wbFmt(exp[0])+'</td><td>'+wbFmt(exp[1])+'</td></tr><tr><th>Group 2</th><td>'+wbFmt(exp[2])+'</td><td>'+wbFmt(exp[3])+'</td></tr></tbody></table></div>';
      } else if(method==="anova"){
        var groups=$("wb-anova-groups").value.split(";").map(function(g){return wbParse(g);});
        if(groups.length<3||groups.some(function(g){return g.length<2;}))throw new Error("Enter at least three groups, with at least two observations in each group. Separate groups with semicolons.");
        var all=[].concat.apply([],groups),grand=wbMean(all),ssb=groups.reduce(function(s,g){return s+g.length*Math.pow(wbMean(g)-grand,2);},0),ssw=groups.reduce(function(s,g){var m=wbMean(g);return s+g.reduce(function(q,v){return q+(v-m)*(v-m);},0);},0),df1=groups.length-1,df2=all.length-groups.length,msb=ssb/df1,msw=ssw/df2;
        if(msw===0)throw new Error("Within-group variation is zero; the F statistic is undefined or infinite.");
        var F=msb/msw,xx=df2/(df2+df1*F),p=wbBetaI(xx,df2/2,df1/2),eta=ssb/(ssb+ssw);
        resultHtml='<h3>One-way ANOVA results</h3>'+wbReadout([["Groups (k)",groups.length],["Total observations (N)",all.length],["F statistic",wbFmt(F)],["df between / within",df1+" / "+df2],["p-value",p<.001?"< 0.001":wbFmt(p)],["Eta-squared",wbFmt(eta)]])+'<p><strong>Group means:</strong> '+groups.map(function(g,i){return "Group "+(i+1)+": "+wbFmt(wbMean(g))+" (n="+g.length+")";}).join("; ")+'</p><p><strong>Interpretation:</strong> '+(p<.05?"There is evidence that at least one group mean differs.":"There is insufficient evidence that group means differ.")+' A significant omnibus test does not identify which groups differ; use appropriate post-hoc comparisons.</p><p class="muted">Classical one-way ANOVA assumes independent observations, approximately normal residuals within groups and equal variances. Consider Welch ANOVA when variances differ and a multilevel model when observations are clustered.</p>';
        plotHtml='<strong>Group mean overview</strong><div class="readout">'+groups.map(function(g,i){return '<div><span>Group '+(i+1)+' mean</span><strong>'+wbFmt(wbMean(g))+'</strong><small>n = '+g.length+'</small></div>';}).join("")+'</div>';
      }
      output.innerHTML=resultHtml; if(plotHtml){plot.innerHTML=plotHtml;plot.hidden=false;}
    } catch(e) {error.textContent=e.message||"Unable to calculate. Check the values and try again.";error.hidden=false;output.innerHTML="";}
  }
  function wbSetInputs() {
    var method=$("workbench-method").value;
    $("workbench-paired").hidden=method!=="paired";
    $("workbench-correlation").hidden=method!=="pearson"&&method!=="spearman";
    $("workbench-chi").hidden=method!=="chi";
    $("workbench-anova").hidden=method!=="anova";
    $("workbench-output").innerHTML='<p class="muted">Enter observations and select Run analysis.</p>';
    $("workbench-plot").hidden=true;$("workbench-error").hidden=true;
  }
  function wbLoadExample() {
    var method=$("workbench-method").value;
    if(method==="paired"){$("wb-paired-a").value="118, 124, 130, 116, 128, 122";$("wb-paired-b").value="120, 126, 132, 119, 130, 124";}
    else if(method==="pearson"||method==="spearman"){$("wb-corr-x").value="1, 2, 3, 4, 5, 6";$("wb-corr-y").value="42, 48, 55, 57, 65, 68";}
    else if(method==="chi"){$("wb-chi-a").value=18;$("wb-chi-b").value=42;$("wb-chi-c").value=12;$("wb-chi-d").value=78;}
    else $("wb-anova-groups").value="2800, 2950, 2700, 3100; 3000, 3150, 2900, 3250; 3200, 3350, 3100, 3450";
  }
  function wbClear() {
    document.querySelectorAll("#interactive-calculator textarea").forEach(function(el){el.value="";});
    ["wb-chi-a","wb-chi-b","wb-chi-c","wb-chi-d"].forEach(function(id){$(id).value="";});
    $("workbench-output").innerHTML='<p class="muted">Values cleared. Enter new observations to continue.</p>';
    $("workbench-plot").hidden=true;$("workbench-error").hidden=true;
  }

}());