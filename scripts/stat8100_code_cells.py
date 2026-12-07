"""Verified code cells for the STAT 8100 practical companion.

Every string in CODE is executed in the delivered notebook. The HTML companion
renders the same strings, so the two artefacts cannot drift apart.
"""

from textwrap import dedent

CODE = {}

CODE["setup"] = dedent(r'''
    # Reusable setup — run this once before any question.
    from pathlib import Path
    import html as _html
    import json
    import math
    import os
    import warnings
    import base64
    import io

    import numpy as np
    import pandas as pd
    from IPython.display import display
    import matplotlib.pyplot as plt
    import seaborn as sns
    import scipy.stats as st
    import statsmodels.api as sm
    import statsmodels.formula.api as smf
    from statsmodels.stats.multicomp import pairwise_tukeyhsd
    from statsmodels.stats.proportion import (
        proportion_confint,
        proportions_ztest,
        confint_proportions_2indep,
    )
    from statsmodels.stats.stattools import durbin_watson
    from statsmodels.stats.multitest import multipletests
    from statsmodels.duration.survfunc import SurvfuncRight
    from statsmodels.duration.hazard_regression import PHReg

    # Matplotlib's inline backend is the Jupyter default; no IPython-only magic
    # is needed, so this cell also parses and runs under plain Python.
    # Clean paper-style output: no automatic background grid. Individual cells
    # still add a light grid where a scale genuinely needs it.
    sns.set_theme(style="ticks", context="notebook")
    plt.rcParams["figure.dpi"] = 110
    pd.set_option("display.max_columns", 50)
    pd.set_option("display.width", 130)
    warnings.filterwarnings("ignore", category=FutureWarning)

    # JupyterLab does not execute <script> tags inserted into HTML output. The
    # button markup therefore stays in HTML while the handlers are delivered as
    # a separate application/javascript output, which JupyterLab evaluates.
    _output_actions = 0
    try:
        get_ipython()
        _IN_NOTEBOOK = True
    except NameError:
        _IN_NOTEBOOK = False

    def show_publication_table(frame, caption, note="", name="table", index=False):
        """Render a publication-style three-rule table with four working actions."""
        global _output_actions
        if not isinstance(frame, pd.DataFrame):
            frame = pd.DataFrame(frame)
        _output_actions += 1
        uid = "mnh_pub_table_%d" % _output_actions
        table_html = frame.to_html(index=index, border=0, escape=True,
                                   classes="mnh-publication-table")
        caption_html = "<h4 style=\"margin:4px 0 8px\">" + _html.escape(str(caption)) + "</h4>"
        note_html = ('<p class="mnh-table-note"><strong>Note.</strong> ' +
                     _html.escape(str(note)) + '</p>') if note else ""
        style = """
        <style>
        .mnh-publication-wrap{width:100%;overflow-x:auto;color:inherit}
        .mnh-publication-table{border-collapse:collapse;width:100%;font-size:13px;
          font-family:Arial,sans-serif;border-top:2px solid currentColor;
          border-bottom:2px solid currentColor}
        .mnh-publication-table caption{text-align:left;font-weight:700;padding:5px 0 8px}
        .mnh-publication-table thead th{border-bottom:1px solid currentColor;font-weight:700}
        .mnh-publication-table th,.mnh-publication-table td{border-left:0!important;
          border-right:0!important;padding:6px 9px;text-align:right;white-space:normal}
        .mnh-publication-table th:first-child,.mnh-publication-table td:first-child{text-align:left}
        .mnh-publication-table tbody tr{border:0}
        .mnh-table-note{font-size:12px;margin:7px 0 0;line-height:1.45}
        .mnh-pub-actions{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px}
        .mnh-pub-actions button{border:0;border-radius:5px;padding:6px 10px;
          color:#fff;background:#245b86;cursor:pointer;font-size:12px}
        .mnh-pub-actions button:first-child{background:#187342}
        </style>
        """
        controls = ('<div class="mnh-pub-actions" id="' + uid + '-actions">' +
            '<button type="button" id="' + uid + '-copy">Copy Table</button>' +
            '<button type="button" id="' + uid + '-word">Export Word</button>' +
            '<button type="button" id="' + uid + '-csv">Export CSV</button>' +
            '<button type="button" id="' + uid + '-html">Export HTML</button></div>')
        html_doc = ('<!doctype html><html><head><meta charset="utf-8">' + style +
                    '</head><body><div class="mnh-publication-wrap">' +
                    caption_html + table_html + note_html + '</div></body></html>')
        # The .doc export is Word-compatible HTML, requiring no extra package.
        csv_text = frame.to_csv(index=index)
        copy_text = frame.to_csv(index=index, sep="\t")
        bundle = {"text/plain": copy_text,
                  "text/html": style + controls + '<div class="mnh-publication-wrap">' +
                               caption_html + table_html + note_html + '</div>'}
        if _IN_NOTEBOOK:
            display(bundle, raw=True)
            js = """
            (function(){
              var id=__ID__;
              function download(text,name,type){
                var blob=new Blob([text],{type:type});
                var url=URL.createObjectURL(blob),a=document.createElement('a');
                a.href=url;a.download=name;document.body.appendChild(a);a.click();
                a.remove();setTimeout(function(){URL.revokeObjectURL(url);},1000);
              }
              function bind(){
                var root=document.getElementById(id+'-actions');
                if(!root){setTimeout(bind,50);return;}
                var table=root.parentNode.querySelector('table');
                var wrap=root.parentNode.querySelector('.mnh-publication-wrap');
                var csv=__CSV__,html=__HTML__,word=__WORD__;
                root.querySelector('#'+id+'-copy').onclick=function(){
                  var text=table.innerText;
                  if(navigator.clipboard&&navigator.clipboard.writeText){
                    navigator.clipboard.writeText(text).then(function(){this.textContent='Copied';}.bind(this));
                  }else{this.textContent='Clipboard unavailable';}
                };
                root.querySelector('#'+id+'-word').onclick=function(){
                  download(word,'__NAME__.doc','application/msword');this.textContent='Exported';
                };
                root.querySelector('#'+id+'-csv').onclick=function(){
                  download(csv,'__NAME__.csv','text/csv;charset=utf-8');this.textContent='Exported';
                };
                root.querySelector('#'+id+'-html').onclick=function(){
                  download(html,'__NAME__.html','text/html;charset=utf-8');this.textContent='Exported';
                };
              }bind();
            })();
            """.replace("__ID__",json.dumps(uid)).replace("__CSV__",json.dumps(csv_text))
            js=js.replace("__HTML__",json.dumps(html_doc)).replace("__WORD__",json.dumps(html_doc))
            js=js.replace("__NAME__",_html.escape(str(name),quote=True))
            display({"application/javascript":js},raw=True)
        else:
            print(html_doc)
        return frame

    def show_output(obj, name="result"):
        """Display figures/text with native Copy and Export; render DataFrames as publication tables."""
        if isinstance(obj, pd.DataFrame):
            return show_publication_table(
                obj,
                caption=name.replace("_", " ").title(),
                note="Values are shown as calculated; interpret alongside the analysis and missing-data rules.",
                name=name,
            )
        global _output_actions
        _output_actions += 1
        uid = "mnh_stat8100_output_%d" % _output_actions
        png_bytes = None

        if hasattr(obj, "to_csv") and hasattr(obj, "to_html"):
            copy_text = obj.to_string()
            export_text = obj.to_csv()
            export_name = name + ".csv"
            mime = "text/csv;charset=utf-8"
            view = obj.to_html(classes="mnh-table", border=0, escape=True)
            style = (
                "<style>.mnh-table{border-collapse:collapse;width:100%;font-size:13px}"
                ".mnh-table th,.mnh-table td{padding:4px 8px;text-align:right;border-bottom:1px solid #ddd}"
                ".mnh-table th{border-top:2px solid #222;border-bottom:1px solid #222}"
                ".mnh-table th:first-child,.mnh-table td:first-child{text-align:left}</style>"
            )
            plain_text = copy_text
        elif hasattr(obj, "savefig"):
            buffer = io.BytesIO()
            obj.savefig(buffer, format="png", bbox_inches="tight")
            png_bytes = buffer.getvalue()
            image_url = "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")
            copy_text = image_url
            export_text = image_url
            export_name = name + ".png"
            mime = "image/png"
            view = ('<img src="' + image_url + '" alt="' +
                    _html.escape(name, quote=True) +
                    '" style="max-width:100%;height:auto">')
            style = ""
            plain_text = "Figure: " + name
        else:
            copy_text = str(obj)
            export_text = copy_text
            export_name = name + ".txt"
            mime = "text/plain;charset=utf-8"
            view = "<pre>" + _html.escape(copy_text) + "</pre>"
            style = ""
            plain_text = copy_text

        def esc(value):
            return value.replace("&", "&amp;").replace("<", "&lt;")

        controls = (
            '<div id="' + uid + '-actions" style="display:flex;justify-content:flex-end;gap:6px;margin-bottom:6px">'
            '<button id="' + uid + '-copy" type="button" title="Copy output" '
            'style="background-color:#1b8a3a;color:#fff;border:0;border-radius:6px;padding:5px 10px;cursor:pointer">'
            '&#128203; Copy</button>'
            '<button id="' + uid + '-export" type="button" title="Export output" '
            'style="background-color:#123c69;color:#fff;border:0;border-radius:6px;padding:5px 10px;cursor:pointer">'
            '&#8681; Export</button>'
            '</div>'
        )
        hidden = (
            '<pre id="' + uid + '-copy-text" style="display:none">' + esc(copy_text) + '</pre>'
            '<pre id="' + uid + '-export-text" style="display:none">' + esc(export_text) + '</pre>'
        )
        actions_js = """
        (function () {
            var uid = "__UID__";
            var fileName = __FILE__;
            var mime = "__MIME__";
            function attach() {
                var copyButton = document.getElementById(uid + "-copy");
                var exportButton = document.getElementById(uid + "-export");
                var copyNode = document.getElementById(uid + "-copy-text");
                var exportNode = document.getElementById(uid + "-export-text");
                if (!copyButton || !exportButton || !copyNode || !exportNode) {
                    window.setTimeout(attach, 50);
                    return;
                }
                var copyText = copyNode.textContent;
                var exportText = exportNode.textContent;
                function label(button, text) { button.textContent = text; }
                function fallbackCopy(text) {
                    if (navigator.clipboard && navigator.clipboard.writeText) {
                        return navigator.clipboard.writeText(text).then(function () { label(copyButton, "Copied"); });
                    }
                    label(copyButton, "Copy blocked");
                }
                copyButton.onclick = function () {
                    if (copyText.indexOf("data:image/png;base64,") === 0) {
                        if (window.ClipboardItem && navigator.clipboard.write) {
                            fetch(copyText).then(function (r) { return r.blob(); }).then(function (blob) {
                                return navigator.clipboard.write([new ClipboardItem({"image/png": blob})]);
                            }).then(function () { label(copyButton, "Copied"); }).catch(function () { fallbackCopy(copyText); });
                        } else {
                            fallbackCopy(copyText);
                        }
                    } else {
                        fallbackCopy(copyText);
                    }
                };
                exportButton.onclick = function () {
                    var link = document.createElement("a");
                    link.download = fileName;
                    var url = "";
                    if (exportText.indexOf("data:image/png;base64,") === 0) {
                        link.href = exportText;
                    } else {
                        var blob = new Blob([exportText], {type: mime});
                        url = URL.createObjectURL(blob);
                        link.href = url;
                    }
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                    if (url) { window.setTimeout(function () { URL.revokeObjectURL(url); }, 0); }
                    label(exportButton, "Exported");
                };
            }
            attach();
        })();
        """.replace("__UID__", uid).replace("__FILE__", json.dumps(export_name)).replace("__MIME__", mime)

        bundle = {
            "text/plain": plain_text,
            "text/html": style + controls + view + hidden,
        }
        if png_bytes is not None:
            # Keep the real PNG in the notebook record while JupyterLab renders
            # the HTML bundle that carries the two action buttons.
            bundle["image/png"] = png_bytes

        if _IN_NOTEBOOK:
            display(bundle, raw=True)
            display({"application/javascript": actions_js}, raw=True)
        else:
            print("Displayed " + name + " — open the notebook in JupyterLab to use Copy and Export.")
        return obj

    # Give every remaining output and every code cell its own action buttons.
    # show_output() covers figures and tables it renders directly; this
    # bootstrap catches printed tables/text, code cell sources and any output
    # added later. Handlers are delivered as application/javascript because
    # JupyterLab never executes <script> tags placed in HTML output.
    _GLOBAL_ACTIONS_HTML = r"""
    <div data-mnh-bootstrap="1" style="padding:8px 10px;border:1px solid #286;background:#eef8f1;color:#174b2c;border-radius:6px;font-size:13px">
      All code cells and outputs now have <strong>Copy</strong> and <strong>Export</strong> buttons. The buttons appear at the top-right of each code cell and output block, including printed tables and text.
    </div>
    """
    _GLOBAL_ACTIONS_JS = r"""
    (function () {
      "use strict";
      if (window.__mnhNotebookActionsReady) { return; }
      window.__mnhNotebookActionsReady = true;
      var seq = 0;

      function pad(value) {
        var text = String(value);
        while (text.length < 3) { text = "0" + text; }
        return text;
      }
      function setLabel(button, text) { button.textContent = text; }
      function legacyCopy(text, button) {
        var area = document.createElement("textarea");
        area.value = text;
        area.style.position = "fixed";
        area.style.opacity = "0";
        document.body.appendChild(area);
        area.select();
        try { document.execCommand("copy"); setLabel(button, "✓ Copied"); }
        catch (_) { setLabel(button, "Copy blocked"); }
        document.body.removeChild(area);
      }
      function copyText(text, button) {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(
            function () { setLabel(button, "✓ Copied"); },
            function () { legacyCopy(text, button); }
          );
        } else {
          legacyCopy(text, button);
        }
      }
      function copyImage(url, button) {
        if (window.ClipboardItem && navigator.clipboard && navigator.clipboard.write) {
          fetch(url).then(function (response) { return response.blob(); })
            .then(function (blob) { return navigator.clipboard.write([new ClipboardItem({"image/png": blob})]); })
            .then(function () { setLabel(button, "✓ Copied"); })
            .catch(function () { copyText(url, button); });
        } else {
          copyText(url, button);
        }
      }
      function download(content, name, mime, isUrl) {
        var link = document.createElement("a");
        link.download = name;
        if (isUrl) {
          link.href = content;
        } else {
          var url = URL.createObjectURL(new Blob([content], {type: mime}));
          link.href = url;
        }
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        if (!isUrl) { window.setTimeout(function () { URL.revokeObjectURL(link.href); }, 0); }
      }
      function actionButton(text, title, kind, handler) {
        var button = document.createElement("button");
        button.type = "button";
        button.textContent = text;
        button.title = title;
        button.setAttribute("data-mnh-action", kind);
        button.style.cssText = "background:#1b8a3a;color:#fff;border:0;border-radius:6px;padding:4px 9px;font-size:12px;cursor:pointer";
        button.addEventListener("click", handler);
        return button;
      }
      function csvCell(value) {
        var text = value === null || value === undefined ? "" : String(value);
        return /[",\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
      }
      function tableData(table) {
        var rows = [].map.call(table.querySelectorAll("tr"), function (row) {
          return [].map.call(row.querySelectorAll("th,td"), function (cell) {
            return (cell.textContent || "").trim();
          });
        });
        return {
          tsv: rows.map(function (row) { return row.join("\t"); }).join("\n"),
          csv: rows.map(function (row) { return row.map(csvCell).join(","); }).join("\n")
        };
      }
      function outputInfo(output) {
        var table = output.querySelector("table");
        if (table) {
          var data = tableData(table);
          return {kind: "table", copy: data.tsv, export: data.csv, ext: "csv", mime: "text/csv;charset=utf-8"};
        }
        var image = output.querySelector('img[src^="data:image/png;base64,"]');
        if (image) {
          var url = image.getAttribute("src");
          return {kind: "image", copy: url, export: url, ext: "png", mime: "image/png", isUrl: true};
        }
        var text = (output.textContent || "").replace(/\u00a0/g, " ").trim();
        return {kind: "text", copy: text, export: text, ext: "txt", mime: "text/plain;charset=utf-8"};
      }
      function wireFigure(output) {
        var copyButton = output.querySelector('button[data-jupyter-id$="-copy"]');
        var exportButton = output.querySelector('button[data-jupyter-id$="-export"]');
        if (!copyButton || !exportButton) { return; }
        var image = output.querySelector('img[src^="data:image/png;base64,"]');
        var table = output.querySelector("table");
        var copyValue;
        var exportValue;
        var ext;
        var mime;
        if (image) {
          copyValue = image.getAttribute("src");
          exportValue = copyValue;
          ext = "png";
          mime = "image/png";
        } else if (table) {
          var data = tableData(table);
          copyValue = data.tsv;
          exportValue = data.csv;
          ext = "csv";
          mime = "text/csv;charset=utf-8";
        } else {
          copyValue = (output.textContent || "").trim();
          exportValue = copyValue;
          ext = "txt";
          mime = "text/plain;charset=utf-8";
        }
        var isUrl = !!image;
        seq += 1;
        output.setAttribute("data-mnh-actions", "1");
        copyButton.onclick = function () {
          if (isUrl) { copyImage(copyValue, copyButton); }
          else { copyText(copyValue, copyButton); }
        };
        exportButton.onclick = function () {
          download(exportValue, "mnh_output_" + pad(seq) + "." + ext, mime, isUrl);
          setLabel(exportButton, "✓ Exported");
        };
      }
      function addOutputActions(output) {
        // Question code cells receive one toolbar for their complete output area.
        if (output.closest && output.closest(".jp-CodeCell")) { return; }
        if (output.getAttribute("data-mnh-actions") === "1") { return; }
        if ((output.textContent || "").indexOf("All code cells and outputs now have") >= 0) { return; }
        if (output.querySelector(".mnh-pub-actions")) { output.setAttribute("data-mnh-actions", "1"); return; }
        if (output.querySelector('button[data-jupyter-id^="mnh_stat8100_output_"]')) {
          wireFigure(output);
          return;
        }
        var info = outputInfo(output);
        if (!info.copy) { return; }
        seq += 1;
        output.setAttribute("data-mnh-actions", "1");
        var head = document.createElement("div");
        head.setAttribute("data-mnh-output-actions", "1");
        head.style.cssText = "display:flex;justify-content:flex-end;gap:6px;margin:6px 0";
        var copy = actionButton("📋 Copy", "Copy output", "output-copy", function () {
          if (info.kind === "image") { copyImage(info.copy, copy); }
          else { copyText(info.copy, copy); }
        });
        var exportButton = actionButton("⇩ Export", "Export output", "output-export", function () {
          download(info.export, "mnh_output_" + pad(seq) + "." + info.ext, info.mime, !!info.isUrl);
          setLabel(exportButton, "✓ Exported");
        });
        head.appendChild(copy);
        head.appendChild(exportButton);
        output.insertBefore(head, output.firstChild);
      }
      function addCellActions(cell) {
        if (!cell.classList || !cell.classList.contains("jp-CodeCell")) { return; }
        var input = cell.querySelector(".jp-InputArea");
        if (!input || input.querySelector("[data-mnh-cell-actions]")) { return; }
        var editor = cell.querySelector(".cm-content");
        if (!editor) { return; }
        var index = cell.getAttribute("data-windowed-list-index") || "0";
        input.setAttribute("data-mnh-cell-actions", "1");
        var bar = document.createElement("div");
        bar.setAttribute("data-mnh-cell-bar", "1");
        bar.style.cssText = "display:flex;justify-content:flex-end;gap:6px;padding:0 8px 5px";
        var copy = actionButton("📋 Copy code", "Copy this code cell", "cell-copy", function () {
          copyText(editor.innerText || editor.textContent || "", copy);
        });
        var exportButton = actionButton("⇩ Export code", "Export this code cell as .py", "cell-export", function () {
          download(editor.innerText || editor.textContent || "", "mnh_code_cell_" + pad(Number(index)) + ".py", "text/x-python;charset=utf-8", false);
          setLabel(exportButton, "✓ Exported");
        });
        bar.appendChild(copy);
        bar.appendChild(exportButton);
        input.insertBefore(bar, input.firstChild);
      }
      function questionOutputActions(cell) {
        var area = cell.querySelector(".jp-OutputArea");
        if (!area || area.getAttribute("data-mnh-question-actions") === "1") { return; }
        var content = area.querySelector(".jp-OutputArea-child, .jp-OutputArea-output") || area;
        if (!(content.textContent || "").trim() && !content.querySelector("img,svg,table,canvas")) { return; }
        area.setAttribute("data-mnh-question-actions", "1");
        var bar = document.createElement("div");
        bar.setAttribute("data-mnh-question-toolbar", "1");
        bar.style.cssText = "display:flex;justify-content:flex-end;gap:7px;margin:0 0 8px;padding:5px 7px;border-bottom:1px solid #cbd5e1";
        var copy = actionButton("📋 Copy complete output", "Copy all text and tables from this question output", "question-output-copy", function () {
          var clone = area.cloneNode(true);
          var toolbar = clone.querySelector("[data-mnh-question-toolbar]");
          if (toolbar) { toolbar.remove(); }
          var plain = (clone.innerText || clone.textContent || "").trim();
          var rich = "<html><body>" + clone.innerHTML + "</body></html>";
          if (window.ClipboardItem && navigator.clipboard && navigator.clipboard.write) {
            var item = new ClipboardItem({
              "text/html": new Blob([rich], {type:"text/html"}),
              "text/plain": new Blob([plain], {type:"text/plain"})
            });
            navigator.clipboard.write([item]).then(
              function () { setLabel(copy, "✓ Copied"); },
              function () { copyText(plain, copy); }
            );
          } else { copyText(plain, copy); }
        });
        var exportButton = actionButton("⇩ Export complete output", "Export all narrative, tables and figures as a self-contained HTML file", "question-output-export", function () {
          var clone = area.cloneNode(true);
          var toolbar = clone.querySelector("[data-mnh-question-toolbar]");
          if (toolbar) { toolbar.remove(); }
          var title = cell.querySelector(".jp-InputArea .cm-content");
          title = title ? (title.innerText || title.textContent || "STAT 8100 question").split("\\n")[0] : "STAT 8100 question output";
          var safeTitle = title.replace(/[<>]/g, "").slice(0,80);
          var documentHtml = "<!doctype html><html><head><meta charset='utf-8'><title>" +
            safeTitle + "</title><style>body{font:14px Arial,sans-serif;line-height:1.5;padding:24px;color:#172033}" +
            "table{border-collapse:collapse;max-width:100%}th,td{padding:6px 9px;border-bottom:1px solid #ccd3dc;text-align:left}" +
            "img,svg{max-width:100%;height:auto}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style></head><body><h2>" +
            safeTitle + "</h2>" + clone.innerHTML + "</body></html>";
          download(documentHtml, "STAT8100_" + safeTitle.replace(/[^a-z0-9]+/gi,"_").slice(0,50) + "_output.html",
            "text/html;charset=utf-8", false);
          setLabel(exportButton, "✓ Exported");
        });
        bar.appendChild(copy);
        bar.appendChild(exportButton);
        area.insertBefore(bar, area.firstChild);
      }
      function scan() {
        [].forEach.call(document.querySelectorAll(".jp-Cell.jp-CodeCell"), function(cell) {
          addCellActions(cell);
          questionOutputActions(cell);
        });
        [].forEach.call(document.querySelectorAll(".jp-OutputArea-output"), addOutputActions);
      }
      scan();
      // Observe newly rendered cell outputs: question cells are often executed
      // after setup, so a one-time scan would miss their output toolbar.
      if (window.MutationObserver && document.body) {
        var observer = new MutationObserver(function() { scan(); });
        observer.observe(document.body, {childList:true, subtree:true});
      }
    })();
    """
    if _IN_NOTEBOOK:
        display({"text/plain": "All code cells and outputs have Copy/Export buttons.",
                 "text/html": _GLOBAL_ACTIONS_HTML}, raw=True)
        display({"application/javascript": _GLOBAL_ACTIONS_JS}, raw=True)

    DATA_FILES = {
        "anc": "anc_cohort.csv",
        "bp": "bp_paired.csv",
        "survival": "postpartum_survival.csv",
    }
    NUMERIC_COLUMNS = {
        "anc": ["age", "parity", "bmi", "anc_visits", "hb", "anaemia",
                "preterm", "gest_age", "birthweight", "low_bw"],
        "bp": ["sbp_booking", "sbp_36wk"],
        "survival": ["time_days", "readmitted", "age"],
    }
    REQUIRED_COLUMNS = {
        "anc": {
            "id", "age", "education", "facility_type", "parity", "bmi",
            "anc_visits", "iptp3", "hb", "anaemia", "gest_age", "preterm",
            "birthweight", "low_bw",
        },
        "bp": {"id", "sbp_booking", "sbp_36wk"},
        "survival": {"id", "time_days", "readmitted", "anaemia", "delivery_mode", "age"},
    }
    QUESTION_IDS = [f"Q{i}" for i in range(1, 11)]


    def _identify_dataset(path, columns):
        """Identify the known teaching dataset from its filename or columns."""
        filename = Path(path).stem.lower()
        aliases = {
            "anc": {"anc_cohort", "anc", "antenatal"},
            "bp": {"bp_paired", "bp", "blood_pressure"},
            "survival": {"postpartum_survival", "survival", "readmission"},
        }
        for key, names in aliases.items():
            if filename in names:
                return key
        columns = set(columns)
        signatures = {
            "anc": {"birthweight", "gest_age", "iptp3", "preterm", "low_bw"},
            "bp": {"sbp_booking", "sbp_36wk"},
            "survival": {"time_days", "readmitted", "delivery_mode"},
        }
        matches = [key for key, required in signatures.items() if required.issubset(columns)]
        return matches[0] if len(matches) == 1 else None


    def resolve_data_paths():
        """Open one multi-select dialog for CSV/Excel files; fall back to bundled CSVs."""
        env_dir = os.environ.get("MNH_DATA_DIR")
        candidates = [Path(env_dir).expanduser().resolve()] if env_dir else []
        here = Path.cwd().resolve()
        for _ in range(7):
            candidates.extend([here / "frontend" / "resources" / "samples",
                               here / "resources" / "samples", here / "samples", here])
            here = here.parent
        discovered = {}
        for folder in candidates:
            if not folder.is_dir():
                continue
            for path in sorted(folder.glob("*.csv")):
                try:
                    key = _identify_dataset(path, pd.read_csv(path, nrows=0).columns)
                except Exception:
                    continue
                if key and key not in discovered:
                    discovered[key] = path.resolve()
            if len(discovered) == len(DATA_FILES):
                break

        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            root.update()
            selected = filedialog.askopenfilenames(
                parent=root,
                title="Select one or more CSV files for your analysis",
                filetypes=[
                    ("Supported data files", "*.csv *.xlsx *.xls"),
                    ("CSV files", "*.csv"),
                    ("Excel workbooks", "*.xlsx *.xls"),
                    ("All files", "*.*"),
                ],
            )
            root.attributes("-topmost", False)
            root.destroy()
        except Exception:
            selected = ()

        if selected:
            chosen = {}
            for item in selected:
                path = Path(item).expanduser().resolve()
                if path.suffix.lower() not in {".csv", ".xlsx", ".xls"}:
                    raise ValueError(f"Unsupported file type: {path.name}. Select CSV or Excel files.")
                if path.suffix.lower() == ".csv":
                    columns = pd.read_csv(path, nrows=0).columns
                    key = _identify_dataset(path, columns)
                    if key and key in chosen:
                        raise ValueError(
                            f"More than one file was selected for {key!r}: "
                            f"'{chosen[key].name}' and '{path.name}'. Select one file per dataset type."
                        )
                    chosen[key or path.stem] = path
                else:
                    try:
                        workbook = pd.ExcelFile(path)
                    except ImportError as exc:
                        raise ImportError(
                            "Excel upload requires openpyxl. Install it with: "
                            "python -m pip install openpyxl"
                        ) from exc
                    for sheet in workbook.sheet_names:
                        columns = pd.read_excel(workbook, sheet_name=sheet, nrows=0).columns
                        key = _identify_dataset(path, columns)
                        if key and key in chosen:
                            raise ValueError(
                                f"More than one selected sheet/file matches {key!r}. "
                                "Select only one sheet for each recognised teaching dataset."
                            )
                        chosen[key or f"{path.stem}__{sheet}"] = path
            discovered = chosen
        if not discovered:
            raise FileNotFoundError(
                "No recognised teaching dataset was found. Select one or more CSV/Excel files, "
                "or set MNH_DATA_DIR to a folder containing the teaching CSV files."
            )
        return discovered


    def load_frame(path, key=None, sheet_name=None):
        """Load CSV or Excel data, validate recognised teaching datasets and normalise values."""
        path = Path(path)
        if path.suffix.lower() == ".csv":
            frame = pd.read_csv(
                path, keep_default_na=False,
                na_values=["", "NA", "N/A", "NaN", "nan", "null", "NULL"],
            )
        elif path.suffix.lower() in {".xlsx", ".xls"}:
            try:
                frame = pd.read_excel(
                    path, sheet_name=sheet_name if sheet_name is not None else 0,
                    keep_default_na=False,
                    na_values=["", "NA", "N/A", "NaN", "nan", "null", "NULL"],
                )
            except ImportError as exc:
                raise ImportError(
                    "Excel upload requires openpyxl. Install it with: "
                    "python -m pip install openpyxl"
                ) from exc
        else:
            raise ValueError(f"Unsupported data file: {path.name}")
        if key in REQUIRED_COLUMNS:
            missing = sorted(REQUIRED_COLUMNS[key] - set(frame.columns))
            if missing:
                raise ValueError(
                    f"{path.name} is missing required {key} dataset columns: "
                    f"{', '.join(missing)}."
                )
        for column in frame.select_dtypes(include=["object", "string"]).columns:
            frame[column] = frame[column].str.strip()
        for column in NUMERIC_COLUMNS.get(key, []):
            if column in frame.columns:
                frame[column] = pd.to_numeric(frame[column], errors="coerce")
        return frame


    def load_csv(key, path):
        """Compatibility wrapper for existing question code and tests."""
        return load_frame(path, key=key)


    # One shared registry is initialized before the browser upload control appears.
    # Uploads are read into memory-backed DataFrames; question cells never need to
    # reopen files or know where the browser stored them.
    DATA_PATHS = {}
    DATASETS = {}
    STAT8100_DATASETS = {}
    dataframes = {}
    DATASET_METADATA = {}
    DATA_DIR = Path.cwd()
    anc = bp = surv = df = None
    _UPLOAD_WIDGET = None
    _UPLOAD_STATUS = None

    def _normalise_upload_items(value):
        """Support ipywidgets 7 (dict) and 8 (tuple of file dictionaries)."""
        if isinstance(value, dict):
            return list(value.values())
        if isinstance(value, (tuple, list)):
            return list(value)
        return []

    def register_uploaded_files(upload_items):
        """Validate, identify and register all selected CSV/Excel files atomically."""
        global anc, bp, surv, df, DATA_DIR
        items = _normalise_upload_items(upload_items)
        if not items:
            raise ValueError("Choose at least one CSV or Excel file before continuing.")

        staged = []
        seen_types = set()
        for item in items:
            filename = str(item.get("name") or item.get("metadata", {}).get("name") or "upload.csv")
            suffix = Path(filename).suffix.lower()
            if suffix not in {".csv", ".xlsx", ".xls"}:
                raise ValueError(f"Unsupported file type: {filename}. Upload CSV or Excel files.")
            raw = item.get("content", b"")
            if hasattr(raw, "tobytes"):
                raw = raw.tobytes()
            raw = bytes(raw)
            if not raw:
                raise ValueError(f"{filename} is empty or could not be read.")

            # Use a temporary path only as a compatibility bridge to the existing
            # validated CSV/Excel loader. The registered DataFrame remains in memory.
            import tempfile
            temp_dir = Path(tempfile.gettempdir()) / "stat8100_uploads"
            temp_dir.mkdir(parents=True, exist_ok=True)
            safe_name = Path(filename).name
            temp_path = temp_dir / safe_name
            counter = 2
            while temp_path.exists():
                temp_path = temp_dir / f"{Path(safe_name).stem}_{counter}{suffix}"
                counter += 1
            temp_path.write_bytes(raw)

            if suffix == ".csv":
                columns = pd.read_csv(temp_path, nrows=0).columns
                sheet_names = [None]
            else:
                try:
                    sheet_names = list(pd.ExcelFile(temp_path).sheet_names)
                except ImportError as exc:
                    raise ImportError(
                        "Excel upload requires openpyxl. Install it with: "
                        "python -m pip install openpyxl"
                    ) from exc
                columns = pd.read_excel(temp_path, sheet_name=sheet_names[0], nrows=0).columns

            canonical = _identify_dataset(temp_path.with_name(filename), columns)
            if canonical and canonical in seen_types:
                raise ValueError(
                    f"More than one uploaded file identifies as {canonical!r}. "
                    "Upload only one file for each recognised teaching dataset."
                )
            if canonical:
                seen_types.add(canonical)

            for sheet_name in sheet_names:
                sheet_columns = columns if sheet_name is None else pd.read_excel(
                    temp_path, sheet_name=sheet_name, nrows=0
                ).columns
                sheet_type = _identify_dataset(temp_path.with_name(filename), sheet_columns)
                frame = load_frame(temp_path, key=sheet_type, sheet_name=sheet_name)
                registry_key = Path(filename).name
                if sheet_name is not None:
                    registry_key += f"::{sheet_name}"
                staged.append((registry_key, filename, sheet_name, sheet_type, temp_path, frame))

        # Reject duplicate canonical types and registry names before mutating
        # the live registry, so a failed upload never leaves a half-updated state.
        staged_keys = [row[0] for row in staged]
        if len(staged_keys) != len(set(staged_keys)):
            raise ValueError("Two uploaded files/sheets have the same registry name. Rename one file or sheet and upload again.")
        staged_types = [row[3] for row in staged if row[3]]
        if len(staged_types) != len(set(staged_types)):
            raise ValueError("More than one uploaded file/sheet maps to the same teaching dataset type.")

        # Commit only after every selected file has loaded and validated successfully.
        DATASETS.clear()
        STAT8100_DATASETS.clear()
        dataframes.clear()
        DATA_PATHS.clear()
        DATASET_METADATA.clear()
        for registry_key, filename, sheet_name, canonical, path_obj, frame in staged:
            if registry_key in STAT8100_DATASETS:
                raise ValueError(f"Duplicate dataset registry key: {registry_key}")
            STAT8100_DATASETS[registry_key] = frame
            dataframes[registry_key] = frame
            if canonical:
                if canonical in DATASETS:
                    raise ValueError(f"Multiple uploads identify as {canonical!r}.")
                DATASETS[canonical] = frame
                DATA_PATHS[canonical] = path_obj
                dataframes.setdefault(canonical, frame)
            DATASET_METADATA[registry_key] = {
                "file": filename,
                "sheet": sheet_name,
                "dataset_type": canonical or "general",
                "rows": int(frame.shape[0]),
                "columns": int(frame.shape[1]),
                "missing_cells": int(frame.isna().sum().sum()),
            }

        anc = DATASETS.get("anc")
        bp = DATASETS.get("bp")
        surv = DATASETS.get("survival")
        df = next(iter(STAT8100_DATASETS.values())) if STAT8100_DATASETS else None
        DATA_DIR = next(iter(DATA_PATHS.values())).parent if DATA_PATHS else Path.cwd()
        return len(staged)

    def require_data(key):
        """Return a registered dataset by canonical alias, filename or registry key."""
        aliases = {
            "anc_cohort.csv": "anc", "anc.csv": "anc", "antenatal.csv": "anc",
            "bp_paired.csv": "bp", "bp.csv": "bp", "blood_pressure.csv": "bp",
            "postpartum_survival.csv": "survival", "survival.csv": "survival",
            "readmission.csv": "survival", "surv": "survival",
        }
        lookup = aliases.get(str(key).strip().lower(), str(key).strip())
        if lookup in DATASETS:
            return DATASETS[lookup]
        for registry_key, frame in STAT8100_DATASETS.items():
            if registry_key.lower() == str(key).strip().lower():
                return frame
            if Path(registry_key.split("::", 1)[0]).stem.lower() == str(key).strip().lower():
                return frame
        expected = DATA_FILES.get(lookup, str(key))
        loaded = ", ".join(STAT8100_DATASETS) or "none"
        raise RuntimeError(
            f"This question requires {expected}, which is not loaded. "
            "Use the upload control in the first cell and select the required CSV/Excel file. "
            f"Currently registered: {loaded}."
        )

    def preview_datasets(rows=6):
        """Show a compact preview and data-quality summary for every registered file."""
        if not STAT8100_DATASETS:
            print("No datasets are registered yet. Upload one or more files above.")
            return
        for registry_key, frame in STAT8100_DATASETS.items():
            meta = DATASET_METADATA[registry_key]
            print(
                f"{registry_key} | {meta['dataset_type']} | "
                f"{meta['rows']} rows × {meta['columns']} columns | "
                f"{meta['missing_cells']} missing cells"
            )
            display(frame.head(rows))
            missing = frame.isna().sum()
            if missing.any():
                display(missing[missing > 0].rename("missing").to_frame())

    def _on_dataset_upload(change):
        """Widget callback: register uploads, refresh aliases, preview and report errors."""
        if change.get("name") != "value" or not change.get("new"):
            return
        from IPython.display import clear_output
        with _UPLOAD_STATUS:
            clear_output(wait=True)
            try:
                count = register_uploaded_files(change["new"])
                print(f"Successfully registered {count} dataset sheet(s).")
                print("Available aliases:", ", ".join(DATASETS) or "general datasets only")
                preview_datasets()
            except Exception as exc:
                print(f"Upload/validation failed: {type(exc).__name__}: {exc}")

    def _register_local_paths(paths):
        """Use local sample paths for automated verification and desktop Python."""
        upload_items = []
        original_paths = {}
        for path in paths:
            path = Path(path).expanduser().resolve()
            upload_items.append({"name": path.name, "content": path.read_bytes()})
            original_paths[path.name] = path
        register_uploaded_files(upload_items)
        for key, path in list(DATA_PATHS.items()):
            expected_name = DATA_FILES.get(key, path.name)
            DATA_PATHS[key] = original_paths.get(expected_name, path)
        if original_paths:
            DATA_DIR = next(iter(original_paths.values())).parent
        return len(upload_items)

    # CI and reproducibility runs may supply MNH_DATA_DIR. In a real Jupyter
    # session, the normal path is the in-notebook browser uploader below.
    _configured_dir = os.environ.get("MNH_DATA_DIR")
    if _configured_dir and Path(_configured_dir).is_dir():
        _local_files = sorted(
            p for p in Path(_configured_dir).expanduser().resolve().iterdir()
            if p.suffix.lower() in {".csv", ".xlsx", ".xls"}
        )
        if _local_files:
            _register_local_paths(_local_files)
            print(f"Automatically registered {len(STAT8100_DATASETS)} dataset(s) from MNH_DATA_DIR.")
            preview_datasets()
    elif _IN_NOTEBOOK:
        try:
            import ipywidgets as widgets
            from IPython.display import display
            _UPLOAD_WIDGET = widgets.FileUpload(
                accept=".csv,.xlsx,.xls",
                multiple=True,
                description="Choose datasets",
                style={"button_color": "#176b45"},
                layout=widgets.Layout(width="100%"),
            )
            _UPLOAD_STATUS = widgets.Output()
            _UPLOAD_WIDGET.observe(_on_dataset_upload, names="value")
            display(widgets.VBox([
                widgets.HTML(
                    "<h3 style='margin:0'>STAT 8100 · Initialise and upload datasets</h3>"
                    "<p style='margin:4px 0 8px'>Select one or more CSV or Excel files. "
                    "Files are identified by filename and column signatures, validated, "
                    "registered once, and previewed below. Then run any Q1–Q10 cell.</p>"
                ),
                _UPLOAD_WIDGET,
                _UPLOAD_STATUS,
            ]))
        except ImportError as exc:
            raise ImportError(
                "The browser file picker requires ipywidgets. Enable the ipywidgets "
                "package in this Jupyter environment, then rerun the initialization cell."
            ) from exc
    else:
        # Plain-Python execution remains supported for automated tests and
        # desktop kernels that cannot render browser widgets.
        _resolved_paths = resolve_data_paths()
        if _resolved_paths:
            _register_local_paths(list(dict.fromkeys(_resolved_paths.values())))
        else:
            print("No local datasets selected. Use this setup in JupyterLab to upload files.")
    RESULTS = {}
    PROGRESS = set()
    print("Shared STAT 8100 analysis environment initialised.")
    print("Next: select your dataset files in the uploader above. Then run Q1–Q10 in any order.")
    RESULTS = {}
    PROGRESS = set()


    def _clean_nan(value):
        if isinstance(value, float) and math.isnan(value):
            return None
        return value


    def jsonable(obj):
        """Convert pandas/numpy results into JSON-safe plain Python values."""
        if obj is pd.NA or obj is pd.NaT:
            return None
        if isinstance(obj, dict):
            return {str(k): jsonable(_clean_nan(v)) for k, v in obj.items()}
        if isinstance(obj, (set, frozenset)):
            return [jsonable(_clean_nan(v)) for v in sorted(obj, key=repr)]
        if isinstance(obj, (list, tuple)):
            return [jsonable(_clean_nan(v)) for v in obj]
        if isinstance(obj, pd.DataFrame):
            return jsonable(obj.to_dict(orient="records"))
        if isinstance(obj, pd.Series):
            return jsonable(obj.to_dict())
        if isinstance(obj, np.ndarray):
            return jsonable(obj.tolist())
        if isinstance(obj, np.generic):
            return jsonable(obj.item())
        if isinstance(obj, complex):
            raise ValueError("Complex results are not JSON-serialisable.")
        return _clean_nan(obj)


    def record(key, value):
        """Store a verified result for the companion's output panel."""
        RESULTS[key] = jsonable(value)
        return RESULTS[key]


    def show_progress():
        bar = "".join("■" if q in PROGRESS else "□" for q in QUESTION_IDS)
        done = sum(q in PROGRESS for q in QUESTION_IDS)
        print(f"Progress: {bar}  {done}/10 questions covered")


    def mark_done(question_id):
        PROGRESS.add(question_id)
        show_progress()


    print("DATA_DIR:", DATA_DIR)
    for key, path in DATA_PATHS.items():
        print(f"  {DATA_FILES[key]}: {path}")
    loaded_shapes = ", ".join(f"{key}={frame.shape}" for key, frame in DATASETS.items())
    print("Teaching datasets loaded:", loaded_shapes or "none")
    show_progress()
''').strip() + "\n"

CODE["audit"] = dedent(r'''
    import hashlib

    audit_rows = []
    for key, path in DATA_PATHS.items():
        frame = DATASETS[key]
        audit_rows.append({
            "dataset": DATA_FILES[key],
            "rows": int(frame.shape[0]),
            "columns": int(frame.shape[1]),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest().upper(),
            "missing_cells": int(frame.isna().sum().sum()),
            "duplicate_rows": int(frame.duplicated().sum()),
        })
    audit_table = pd.DataFrame(audit_rows)
    show_output(audit_table, "dataset_audit")
    audit_result = {"datasets": audit_table.to_dict(orient="records")}

    if anc is not None:
        print("\nANC column order:", list(anc.columns))
        print("\nANC missingness:")
        show_output(anc.isna().sum().rename("missing").reset_index().rename(
            columns={"index": "variable"}), "anc_missingness")
        for column in ("education", "iptp3", "facility_type"):
            if column in anc.columns:
                print(f"\n{column} levels:", anc[column].value_counts(dropna=False).to_dict())

        anaemia_check = (anc["hb"] < 11).astype("Int64") == anc["anaemia"].astype("Int64")
        preterm_check = (anc["gest_age"] < 37).astype("Int64") == anc["preterm"].astype("Int64")
        lowbw_check = (anc["birthweight"] < 2500).astype("Int64") == anc["low_bw"].astype("Int64")
        print("\nDerived-variable checks (mismatches among evaluable rows):")
        print("  anaemia vs hb<11:", int((~anaemia_check.dropna()).sum()),
              "evaluable:", int(anaemia_check.notna().sum()))
        print("  preterm vs gest_age<37:", int((~preterm_check.dropna()).sum()),
              "evaluable:", int(preterm_check.notna().sum()))
        print("  low_bw vs birthweight<2500:", int((~lowbw_check.dropna()).sum()),
              "evaluable:", int(lowbw_check.notna().sum()))
        audit_result.update({
            "education_levels": anc["education"].value_counts(dropna=False).to_dict(),
            "facility_levels": anc["facility_type"].value_counts(dropna=False).to_dict(),
            "iptp3_levels": anc["iptp3"].value_counts(dropna=False).to_dict(),
            "anaemia_mismatches": int((~anaemia_check.dropna()).sum()),
            "preterm_mismatches": int((~preterm_check.dropna()).sum()),
            "lowbw_mismatches": int((~lowbw_check.dropna()).sum()),
        })

    for key, frame in DATASETS.items():
        print(f"{key.upper()} column order:", list(frame.columns))
    record("Audit", audit_result)
''').strip() + "\n"

CODE["q1a"] = dedent(r'''
    n_preterm = int(anc["preterm"].notna().sum())
    n_lowbw = int(anc["low_bw"].notna().sum())
    p_preterm = float(anc["preterm"].mean())
    p_lowbw = float(anc["low_bw"].mean())
    q1a_table = pd.DataFrame({
        "event": ["Preterm delivery", "Low birth weight"],
        "count": [int(anc["preterm"].sum()), int(anc["low_bw"].sum())],
        "denominator": [n_preterm, n_lowbw],
        "sample_proportion": [p_preterm, p_lowbw],
    })
    show_publication_table(q1a_table, caption="STAT 8100 q1a table", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="q1a_table", index=False)
    record("Q1a", q1a_table.to_dict(orient="records"))
''').strip() + "\n"

CODE["q1b"] = dedent(r'''
    preterm_group = anc.loc[anc["preterm"] == 1, "low_bw"]
    term_group = anc.loc[anc["preterm"] == 0, "low_bw"]
    p_lb_given_preterm = float(preterm_group.mean())
    p_lb_given_term = float(term_group.mean())
    q1b_table = pd.DataFrame({
        "stratum": ["Preterm (preterm=1)", "Term (preterm=0)"],
        "low_bw_count": [int(preterm_group.sum()), int(term_group.sum())],
        "stratum_n": [int(preterm_group.size), int(term_group.size)],
        "P(low_bw | stratum)": [p_lb_given_preterm, p_lb_given_term],
    })
    contingency_q1 = pd.crosstab(anc["preterm"], anc["low_bw"], margins=True)
    show_publication_table(q1b_table, caption="STAT 8100 q1b table", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="q1b_table", index=False)
    print("\nContingency table (rows=preterm, columns=low_bw):")
    show_publication_table(contingency_q1, caption="STAT 8100 contingency q1", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="contingency_q1", index=True)
    print(f"\nRisk difference = {p_lb_given_preterm - p_lb_given_term:+.4f}")
    print(f"Risk ratio = {p_lb_given_preterm / p_lb_given_term:.3f}")
    record("Q1b", {
        "table": q1b_table.to_dict(orient="records"),
        "contingency": contingency_q1.to_dict(),
        "risk_difference": p_lb_given_preterm - p_lb_given_term,
        "risk_ratio": p_lb_given_preterm / p_lb_given_term,
    })
''').strip() + "\n"

CODE["q2b"] = dedent(r'''
    desc_columns = ["age", "bmi", "hb", "gest_age", "birthweight"]
    rows = []
    for column in desc_columns:
        series = anc[column]
        q1, q3 = series.quantile([0.25, 0.75])
        rows.append({
            "variable": column,
            "n_non_missing": int(series.notna().sum()),
            "n_missing": int(series.isna().sum()),
            "mean": series.mean(),
            "sd": series.std(ddof=1),
            "median": series.median(),
            "IQR": q3 - q1,
        })
    q2b_summary = pd.DataFrame(rows)
    show_publication_table(q2b_summary, caption="STAT 8100 q2b summary", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="q2b_summary", index=False)
    record("Q2b", q2b_summary.to_dict(orient="records"))
''').strip() + "\n"

CODE["q2c"] = dedent(r'''
    dist_columns = ["birthweight", "gest_age"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    dist_rows = []
    for axis, column in zip(axes, dist_columns):
        values = anc[column].dropna()
        sns.histplot(values, kde=True, bins=24, ax=axis, color="#0b4f8a")
        axis.axvline(values.mean(), color="#d97706", linestyle="--", label="Mean")
        axis.axvline(values.median(), color="#166534", linestyle=":", label="Median")
        axis.set_title(f"Distribution of {column}")
        axis.legend(fontsize=8)
        q1, q3 = values.quantile([0.25, 0.75])
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        dist_rows.append({
            "variable": column,
            "n": int(values.size),
            "mean": values.mean(),
            "median": values.median(),
            "sd": values.std(ddof=1),
            "skewness": values.skew(),
            "iqr_outliers_low": int((values < low).sum()),
            "iqr_outliers_high": int((values > high).sum()),
        })
    plt.tight_layout()
    show_output(plt.gcf(), "q2c_distributions")
    plt.close("all")
    q2c_summary = pd.DataFrame(dist_rows)
    show_publication_table(q2c_summary, caption="STAT 8100 q2c summary", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="q2c_summary", index=False)
    record("Q2c", q2c_summary.to_dict(orient="records"))
''').strip() + "\n"

CODE["q2d"] = dedent(r'''
    corr_data = anc[["gest_age", "birthweight"]].dropna()
    pearson = st.pearsonr(corr_data["gest_age"], corr_data["birthweight"])
    spearman = st.spearmanr(corr_data["gest_age"], corr_data["birthweight"])
    pearson_ci = pearson.confidence_interval(confidence_level=0.95)
    sns.regplot(
        data=corr_data, x="gest_age", y="birthweight",
        scatter_kws={"alpha": 0.55, "s": 24},
        line_kws={"color": "#d97706"}, ax=None,
    )
    plt.title("Gestational age vs birthweight (simulated teaching data)")
    plt.tight_layout()
    show_output(plt.gcf(), "q2d_correlation")
    plt.close("all")
    print(f"Pearson r  = {pearson.statistic:.4f}, p = {pearson.pvalue:.4g}, "
          f"95% CI [{pearson_ci.low:.4f}, {pearson_ci.high:.4f}]")
    print(f"Spearman rho = {spearman.statistic:.4f}, p = {spearman.pvalue:.4g}")
    record("Q2d", {
        "n": int(len(corr_data)),
        "pearson_r": float(pearson.statistic),
        "pearson_p": float(pearson.pvalue),
        "pearson_ci": [float(pearson_ci.low), float(pearson_ci.high)],
        "spearman_rho": float(spearman.statistic),
        "spearman_p": float(spearman.pvalue),
    })
''').strip() + "\n"

CODE["q3a"] = dedent(r'''
    bw = anc["birthweight"].dropna()
    n = int(bw.size)
    mean_bw = float(bw.mean())
    sd_bw = float(bw.std(ddof=1))
    se_bw = sd_bw / np.sqrt(n)
    df_bw = n - 1
    t_crit = float(st.t.ppf(0.975, df_bw))
    manual_ci = (mean_bw - t_crit * se_bw, mean_bw + t_crit * se_bw)
    scipy_ci = st.t.interval(0.95, df=df_bw, loc=mean_bw, scale=se_bw)
    steps = pd.DataFrame({
        "quantity": ["Sample mean", "Sample SD", "n", "df", "Standard error",
                     "Critical t (0.975)", "Manual lower", "Manual upper",
                     "SciPy lower", "SciPy upper"],
        "value": [mean_bw, sd_bw, n, df_bw, se_bw, t_crit,
                  manual_ci[0], manual_ci[1], scipy_ci[0], scipy_ci[1]],
    })
    show_publication_table(steps, caption="STAT 8100 steps", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="steps", index=False)
    print(f"Manual and SciPy endpoints agree to <1e-9: "
          f"{np.allclose(manual_ci, scipy_ci, atol=1e-9)}")
    record("Q3a", {
        "n": n, "mean": mean_bw, "sd": sd_bw, "se": se_bw, "df": df_bw,
        "t_critical": t_crit, "ci": [float(manual_ci[0]), float(manual_ci[1])],
        "scipy_ci": [float(scipy_ci[0]), float(scipy_ci[1])],
    })
''').strip() + "\n"

CODE["q3b"] = dedent(r'''
    anaemia = anc["anaemia"].dropna().astype(int)
    events = int(anaemia.sum())
    denominator = int(anaemia.size)
    prevalence = events / denominator
    wilson_ci = proportion_confint(events, denominator, alpha=0.05, method="wilson")
    print(f"Anaemia events: {events}")
    print(f"Eligible non-missing denominator: {denominator}")
    print(f"Prevalence: {prevalence:.4f} ({prevalence * 100:.2f}%)")
    print(f"Wilson 95% CI: [{wilson_ci[0]:.4f}, {wilson_ci[1]:.4f}]")
    print(f"Records excluded from denominator: {int(anc['anaemia'].isna().sum())}")
    record("Q3b", {
        "events": events, "denominator": denominator,
        "prevalence": float(prevalence),
        "ci": [float(wilson_ci[0]), float(wilson_ci[1])],
        "missing_excluded": int(anc["anaemia"].isna().sum()),
    })
''').strip() + "\n"

CODE["q3d"] = dedent(r'''
    facility_order = ["Urban", "Peri-urban", "Rural"]
    facility_rows = []
    for facility in facility_order:
        values = anc.loc[anc["facility_type"] == facility, "birthweight"].dropna()
        n_f = int(values.size)
        mean_f = float(values.mean())
        sd_f = float(values.std(ddof=1))
        se_f = sd_f / np.sqrt(n_f)
        ci_f = st.t.interval(0.95, df=n_f - 1, loc=mean_f, scale=se_f)
        facility_rows.append({
            "facility_type": facility, "n": n_f, "mean": mean_f, "sd": sd_f,
            "ci_low": ci_f[0], "ci_high": ci_f[1],
        })
    facility_summary = pd.DataFrame(facility_rows)
    show_publication_table(facility_summary, caption="STAT 8100 facility summary", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="facility_summary", index=False)

    # Plot the same deterministic t intervals shown in the table. Seaborn's
    # errorbar=("ci", 95) is a bootstrap interval and would not match them.
    x_positions = np.arange(len(facility_order))
    yerr = np.array([
        facility_summary["mean"] - facility_summary["ci_low"],
        facility_summary["ci_high"] - facility_summary["mean"],
    ])
    fig, ax = plt.subplots(figsize=(7, 4.4))
    ax.errorbar(x_positions, facility_summary["mean"], yerr=yerr,
                fmt="o", capsize=5, color="#0b4f8a")
    ax.set_xticks(x_positions, facility_order)
    ax.set_title("Mean birthweight by facility type with 95% t CIs")
    ax.set_xlabel("Facility type")
    ax.set_ylabel("Birthweight (g)")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    show_output(plt.gcf(), "q3d_facility_ci")
    plt.close("all")
    record("Q3d", facility_summary.to_dict(orient="records"))
''').strip() + "\n"

CODE["q4"] = dedent(r'''
    yes = anc.loc[anc["iptp3"] == "Yes", "birthweight"].dropna()
    no = anc.loc[anc["iptp3"] == "No", "birthweight"].dropna()
    group_summary = pd.DataFrame({
        "iptp3": ["Yes", "No"],
        "n": [int(yes.size), int(no.size)],
        "mean": [yes.mean(), no.mean()],
        "sd": [yes.std(ddof=1), no.std(ddof=1)],
        "median": [yes.median(), no.median()],
    })
    levene = st.levene(yes, no, center="median")
    welch = st.ttest_ind(yes, no, equal_var=False)
    welch_ci = welch.confidence_interval(confidence_level=0.95)
    mean_diff = yes.mean() - no.mean()
    mann = st.mannwhitneyu(yes, no, alternative="two-sided")
    rank_biserial = 2 * mann.statistic / (yes.size * no.size) - 1

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    sns.boxplot(data=anc, x="iptp3", y="birthweight", order=["No", "Yes"], ax=axes[0])
    axes[0].set_title("Birthweight by IPTp3 status")
    sns.histplot(yes, kde=True, color="#166534", label="IPTp3 Yes", ax=axes[1])
    sns.histplot(no, kde=True, color="#b45309", label="IPTp3 No", ax=axes[1])
    axes[1].set_title("Distribution by group")
    axes[1].legend()
    plt.tight_layout()
    show_output(plt.gcf(), "q4_iptp3_comparison")
    plt.close("all")

    show_publication_table(group_summary, caption="STAT 8100 group summary", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="group_summary", index=False)
    print(f"Levene p = {levene.pvalue:.4f}")
    print(f"Welch t = {welch.statistic:.4f}, df = {welch.df:.2f}, "
          f"p = {welch.pvalue:.4g}")
    print(f"Mean difference (Yes - No) = {mean_diff:.2f} g, "
          f"95% CI [{welch_ci.low:.2f}, {welch_ci.high:.2f}]")
    print(f"Wilcoxon rank-sum U = {mann.statistic:.1f}, p = {mann.pvalue:.4g}, "
          f"rank-biserial r = {rank_biserial:.3f}")
    record("Q4", {
        "groups": group_summary.to_dict(orient="records"),
        "levene_p": float(levene.pvalue),
        "welch_t": float(welch.statistic), "welch_df": float(welch.df),
        "welch_p": float(welch.pvalue), "mean_difference": float(mean_diff),
        "welch_ci": [float(welch_ci.low), float(welch_ci.high)],
        "mann_whitney_u": float(mann.statistic),
        "mann_whitney_p": float(mann.pvalue),
        "rank_biserial": float(rank_biserial),
    })
''').strip() + "\n"

CODE["q5"] = dedent(r'''
    paired = bp.copy()
    paired["diff_36wk_minus_booking"] = paired["sbp_36wk"] - paired["sbp_booking"]
    diff = paired["diff_36wk_minus_booking"]
    bp_summary = pd.DataFrame({
        "measure": ["sbp_booking", "sbp_36wk", "paired difference"],
        "n": [int(paired["sbp_booking"].notna().sum()),
              int(paired["sbp_36wk"].notna().sum()), int(diff.notna().sum())],
        "mean": [paired["sbp_booking"].mean(), paired["sbp_36wk"].mean(), diff.mean()],
        "sd": [paired["sbp_booking"].std(ddof=1), paired["sbp_36wk"].std(ddof=1),
               diff.std(ddof=1)],
    })
    shapiro = st.shapiro(diff)
    paired_test = st.ttest_rel(paired["sbp_36wk"], paired["sbp_booking"])
    paired_ci = paired_test.confidence_interval(confidence_level=0.95)
    wrong_independent = st.ttest_ind(
        paired["sbp_36wk"], paired["sbp_booking"], equal_var=False
    )

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    sns.histplot(diff, kde=True, bins=16, ax=axes[0], color="#0b4f8a")
    axes[0].axvline(0, color="#dc2626", linestyle="--")
    axes[0].set_title("Paired differences (36 wk − booking)")
    for _, row in paired.head(20).iterrows():
        axes[1].plot([0, 1], [row["sbp_booking"], row["sbp_36wk"]],
                    marker="o", alpha=0.45, color="#475569")
    axes[1].set_xticks([0, 1], ["Booking", "36 weeks"])
    axes[1].set_title("First 20 paired profiles")
    plt.tight_layout()
    show_output(plt.gcf(), "q5_paired_bp")
    plt.close("all")

    show_publication_table(bp_summary, caption="STAT 8100 bp summary", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="bp_summary", index=False)
    print(f"Shapiro-Wilk on differences: W = {shapiro.statistic:.4f}, "
          f"p = {shapiro.pvalue:.4f}")
    print(f"Paired t = {paired_test.statistic:.4f}, p = {paired_test.pvalue:.4g}")
    print(f"Mean change = {diff.mean():.3f} mmHg, "
          f"95% CI [{paired_ci.low:.3f}, {paired_ci.high:.3f}]")
    print(f"Incorrect independent Welch t = {wrong_independent.statistic:.4f}, "
          f"p = {wrong_independent.pvalue:.4g}")
    record("Q5", {
        "summary": bp_summary.to_dict(orient="records"),
        "shapiro_w": float(shapiro.statistic), "shapiro_p": float(shapiro.pvalue),
        "paired_t": float(paired_test.statistic), "paired_p": float(paired_test.pvalue),
        "mean_change": float(diff.mean()),
        "ci": [float(paired_ci.low), float(paired_ci.high)],
        "incorrect_independent_t": float(wrong_independent.statistic),
        "incorrect_independent_p": float(wrong_independent.pvalue),
    })
''').strip() + "\n"

CODE["q6"] = dedent(r'''
    facility_order = ["Urban", "Peri-urban", "Rural"]
    hb_groups = [anc.loc[anc["facility_type"] == f, "hb"].dropna()
                 for f in facility_order]
    hb_summary = pd.DataFrame({
        "facility_type": facility_order,
        "n": [int(g.size) for g in hb_groups],
        "mean": [g.mean() for g in hb_groups],
        "sd": [g.std(ddof=1) for g in hb_groups],
        "median": [g.median() for g in hb_groups],
    })
    levene_hb = st.levene(*hb_groups, center="median")
    anova = st.f_oneway(*hb_groups)
    anova_df_between = len(hb_groups) - 1
    anova_df_within = int(anc["hb"].notna().sum()) - len(hb_groups)
    tukey = pairwise_tukeyhsd(
        anc["hb"].dropna(),
        anc.loc[anc["hb"].notna(), "facility_type"],
        alpha=0.05,
    )
    tukey_data = tukey.summary().data
    tukey_df = pd.DataFrame(tukey_data[1:], columns=tukey_data[0])
    # Levene is significant on these data, so report a heteroscedastic
    # alternative and treat classical ANOVA/Tukey as assumption-dependent.
    alex_govern = st.alexandergovern(*hb_groups)
    kruskal = st.kruskal(*hb_groups)

    temp = anc.loc[anc["hb"].notna(), ["facility_type", "hb"]].copy()
    temp["residual"] = temp["hb"] - temp.groupby("facility_type")["hb"].transform("mean")
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    sns.boxplot(data=temp, x="facility_type", y="hb", order=facility_order, ax=axes[0])
    axes[0].set_title("Haemoglobin by facility")
    sm.qqplot(temp["residual"], line="45", fit=True, ax=axes[1])
    axes[1].set_title("Q-Q plot of ANOVA residuals")
    sns.scatterplot(x=temp.groupby("facility_type")["hb"].transform("mean"),
                    y=temp["residual"], alpha=0.55, ax=axes[2])
    axes[2].axhline(0, color="#dc2626", linestyle="--")
    axes[2].set_xlabel("Fitted group mean")
    axes[2].set_ylabel("Residual")
    axes[2].set_title("Residuals vs fitted")
    plt.tight_layout()
    show_output(plt.gcf(), "q6_anova_diagnostics")
    plt.close("all")

    show_publication_table(hb_summary, caption="STAT 8100 hb summary", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="hb_summary", index=False)
    print(f"Levene p = {levene_hb.pvalue:.4f}")
    print(f"One-way ANOVA: F({anova_df_between},{anova_df_within}) = "
          f"{anova.statistic:.3f}, p = {anova.pvalue:.4g}")
    print("\nTukey HSD (equal-variance assumption; multiplicity-adjusted):")
    show_publication_table(tukey_df, caption="STAT 8100 tukey df", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="tukey_df", index=False)
    print(f"\nAlexander-Govern test for unequal variances: A = "
          f"{alex_govern.statistic:.4f}, p = {alex_govern.pvalue:.4g}")
    print(f"Kruskal-Wallis H = {kruskal.statistic:.4f}, p = {kruskal.pvalue:.4g}")
    record("Q6", {
        "groups": hb_summary.to_dict(orient="records"),
        "levene_p": float(levene_hb.pvalue),
        "anova_f": float(anova.statistic), "anova_p": float(anova.pvalue),
        "anova_df_between": int(anova_df_between),
        "anova_df_within": int(anova_df_within),
        "tukey": tukey_df.to_dict(orient="records"),
        "alexander_govern_a": float(alex_govern.statistic),
        "alexander_govern_p": float(alex_govern.pvalue),
        "kruskal_h": float(kruskal.statistic), "kruskal_p": float(kruskal.pvalue),
    })
''').strip() + "\n"

CODE["q7a"] = dedent(r'''
    edu_order = ["None", "Primary", "Secondary+"]
    edu = anc.dropna(subset=["education", "anaemia"]).copy()
    edu["education"] = pd.Categorical(edu["education"], categories=edu_order, ordered=True)
    observed = pd.crosstab(edu["education"], edu["anaemia"])
    row_pct = pd.crosstab(edu["education"], edu["anaemia"], normalize="index") * 100
    col_pct = pd.crosstab(edu["education"], edu["anaemia"], normalize="columns") * 100
    chi2, chi_p, chi_df, expected = st.chi2_contingency(observed)
    min_expected = float(expected.min())

    # Deterministic Monte Carlo alternative, used only if expected counts are inadequate.
    mc_p = None
    if min_expected < 5:
        rng = np.random.default_rng(20261122)
        labels = np.repeat(edu["education"].astype(str).to_numpy(), 1)
        outcomes = edu["anaemia"].astype(int).to_numpy()
        statistic = chi2
        exceed = 0
        replicates = 10000
        for _ in range(replicates):
            permuted = rng.permutation(outcomes)
            simulated = pd.crosstab(labels, permuted)
            sim_stat = st.chi2_contingency(simulated)[0]
            exceed += int(sim_stat >= statistic)
        mc_p = (exceed + 1) / (replicates + 1)

    observed.plot(kind="bar", stacked=True, figsize=(7.5, 4.2), color=["#94a3b8", "#0b4f8a"])
    plt.title("Anaemia by education category (simulated teaching data)")
    plt.xlabel("Education")
    plt.ylabel("Count")
    plt.xticks(rotation=0)
    plt.tight_layout()
    show_output(plt.gcf(), "q7a_education_anaemia")
    plt.close("all")

    print("Observed counts:")
    show_publication_table(observed, caption="STAT 8100 observed", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="observed", index=True)
    print("\nRow percentages:")
    show_publication_table(row_pct.round(1), caption="Q7a row percentages", note="Percentages are calculated within each row.", name="q7a_row_percentages", index=True)
    print("\nColumn percentages:")
    show_publication_table(col_pct.round(1), caption="Q7a column percentages", note="Percentages are calculated within each column.", name="q7a_column_percentages", index=True)
    print("\nExpected counts:")
    show_publication_table(pd.DataFrame(expected, index=observed.index,
                       columns=observed.columns).round(2), caption="Q7a expected counts", note="Expected cell counts under the null hypothesis of independence.", name="q7a_expected_counts", index=True)
    print(f"\nChi-square = {chi2:.4f}, df = {chi_df}, p = {chi_p:.4g}")
    print(f"Minimum expected count = {min_expected:.2f}")
    if mc_p is not None:
        print(f"Monte Carlo permutation p = {mc_p:.4g}")
    record("Q7a", {
        "observed": observed.to_dict(),
        "row_percent": row_pct.round(3).to_dict(),
        "column_percent": col_pct.round(3).to_dict(),
        "expected": expected.tolist(),
        "chi2": float(chi2), "df": int(chi_df), "p": float(chi_p),
        "min_expected": min_expected,
        "monte_carlo_p": mc_p,
    })
''').strip() + "\n"

CODE["q7b"] = dedent(r'''
    anaemia_complete = anc["anaemia"].dropna().astype(int)
    x = int(anaemia_complete.sum())
    n = int(anaemia_complete.size)
    p_hat = x / n
    exact = st.binomtest(x, n, p=0.30, alternative="two-sided")
    wilson = proportion_confint(x, n, alpha=0.05, method="wilson")
    print(f"Observed proportion = {x}/{n} = {p_hat:.4f}")
    print(f"Null proportion = 0.30")
    print(f"Exact binomial p = {exact.pvalue:.4g}")
    print(f"Wilson 95% CI = [{wilson[0]:.4f}, {wilson[1]:.4f}]")
    record("Q7b", {
        "x": x, "n": n, "p_hat": float(p_hat), "null_p": 0.30,
        "exact_p": float(exact.pvalue),
        "ci": [float(wilson[0]), float(wilson[1])],
    })
''').strip() + "\n"

CODE["q7c"] = dedent(r'''
    sub = anc.dropna(subset=["anaemia"]).copy()
    sub["anaemia"] = sub["anaemia"].astype(int)
    exposed = sub.loc[sub["anaemia"] == 1, "preterm"]
    unexposed = sub.loc[sub["anaemia"] == 0, "preterm"]
    x1, n1 = int(exposed.sum()), int(exposed.size)
    x0, n0 = int(unexposed.sum()), int(unexposed.size)
    p1, p0 = x1 / n1, x0 / n0
    z_stat, z_p = proportions_ztest([x1, x0], [n1, n0])
    diff_ci = confint_proportions_2indep(
        x1, n1, x0, n0, compare="diff", method="newcomb"
    )
    fisher = st.fisher_exact([[x1, n1 - x1], [x0, n0 - x0]])
    table = pd.DataFrame({
        "group": ["Anaemia", "No anaemia"],
        "preterm_events": [x1, x0],
        "denominator": [n1, n0],
        "proportion": [p1, p0],
    })
    show_publication_table(table, caption="STAT 8100 table", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="table", index=False)
    print(f"Difference = {p1 - p0:+.4f}")
    print(f"Newcombe 95% CI = [{diff_ci[0]:.4f}, {diff_ci[1]:.4f}]")
    print(f"Two-proportion z = {z_stat:.4f}, p = {z_p:.4g}")
    print(f"Fisher exact p = {fisher.pvalue:.4g}")
    record("Q7c", {
        "groups": table.to_dict(orient="records"),
        "difference": float(p1 - p0),
        "ci": [float(diff_ci[0]), float(diff_ci[1])],
        "z": float(z_stat), "z_p": float(z_p), "fisher_p": float(fisher.pvalue),
    })
''').strip() + "\n"

CODE["q8a"] = dedent(r'''
    model_simple = smf.ols("birthweight ~ gest_age", data=anc).fit()
    simple_ci = model_simple.conf_int()
    simple_terms = pd.DataFrame({
        "term": model_simple.params.index,
        "coefficient": model_simple.params.values,
        "std_error": model_simple.bse.values,
        "ci_low": simple_ci.iloc[:, 0].values,
        "ci_high": simple_ci.iloc[:, 1].values,
        "p_value": model_simple.pvalues.values,
    })
    sns.regplot(data=anc, x="gest_age", y="birthweight",
                scatter_kws={"alpha": 0.5, "s": 24},
                line_kws={"color": "#d97706"})
    plt.title(f"Simple linear regression: birthweight ~ gest_age "
              f"(slope = {model_simple.params['gest_age']:.1f} g/week)")
    plt.tight_layout()
    show_output(plt.gcf(), "q8a_simple_regression")
    plt.close("all")
    show_publication_table(simple_terms, caption="STAT 8100 simple terms", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="simple_terms", index=False)
    print(f"R-squared = {model_simple.rsquared:.4f}; n = {int(model_simple.nobs)}")
    record("Q8a", {
        "terms": simple_terms.to_dict(orient="records"),
        "r_squared": float(model_simple.rsquared), "n": int(model_simple.nobs),
    })
''').strip() + "\n"

CODE["q8b"] = dedent(r'''
    anc_model = anc.dropna(subset=["bmi"]).copy()
    formula_base = (
        "birthweight ~ gest_age + bmi + "
        "C(iptp3, Treatment(reference='No')) + anc_visits"
    )
    model_multi = smf.ols(formula_base, data=anc_model).fit()
    multi_ci = model_multi.conf_int()
    multi_terms = pd.DataFrame({
        "term": model_multi.params.index,
        "coefficient": model_multi.params.values,
        "std_error": model_multi.bse.values,
        "ci_low": multi_ci.iloc[:, 0].values,
        "ci_high": multi_ci.iloc[:, 1].values,
        "p_value": model_multi.pvalues.values,
    })
    show_publication_table(multi_terms, caption="STAT 8100 multi terms", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="multi_terms", index=False)
    print(f"R-squared = {model_multi.rsquared:.4f}, "
          f"adjusted R-squared = {model_multi.rsquared_adj:.4f}, "
          f"n = {int(model_multi.nobs)}")
    print("Records excluded for missing BMI:", int(anc["bmi"].isna().sum()))
    record("Q8b", {
        "terms": multi_terms.to_dict(orient="records"),
        "r_squared": float(model_multi.rsquared),
        "adj_r_squared": float(model_multi.rsquared_adj),
        "n": int(model_multi.nobs),
        "missing_bmi_excluded": int(anc["bmi"].isna().sum()),
    })
''').strip() + "\n"

CODE["q8c"] = dedent(r'''
    influence = model_multi.get_influence()
    fitted = model_multi.fittedvalues
    residuals = model_multi.resid
    student_resid = influence.resid_studentized_internal
    leverage = influence.hat_matrix_diag
    # Cook's distance is positional in the fitted model; use the model's own
    # row labels so any rows dropped by the formula are handled correctly.
    cooks = pd.Series(influence.cooks_distance[0], index=fitted.index)
    top_influential = cooks.sort_values(ascending=False).head(5)
    threshold = 4 / int(model_multi.nobs)

    fig, axes = plt.subplots(2, 2, figsize=(12, 9))
    sns.scatterplot(x=fitted, y=residuals, alpha=0.65, ax=axes[0, 0])
    axes[0, 0].axhline(0, color="#dc2626", linestyle="--")
    axes[0, 0].set(title="Residuals vs fitted", xlabel="Fitted", ylabel="Residual")
    sm.qqplot(residuals, line="45", fit=True, ax=axes[0, 1])
    axes[0, 1].set_title("Normal Q-Q of residuals")
    sns.scatterplot(x=fitted, y=np.sqrt(np.abs(student_resid)), alpha=0.65, ax=axes[1, 0])
    axes[1, 0].set(title="Scale-location", xlabel="Fitted",
                   ylabel="sqrt(|studentised residual|)")
    sns.scatterplot(x=leverage, y=student_resid, size=cooks, sizes=(12, 160),
                    alpha=0.6, ax=axes[1, 1])
    axes[1, 1].axhline(0, color="#dc2626", linestyle="--")
    axes[1, 1].axvline(threshold, color="#d97706", linestyle=":")
    axes[1, 1].set(title="Leverage vs studentised residual (bubble = Cook's D)",
                   xlabel="Leverage", ylabel="Studentised residual")
    plt.tight_layout()
    show_output(plt.gcf(), "q8c_regression_diagnostics")
    plt.close("all")

    print(f"Durbin-Watson statistic = {durbin_watson(residuals):.4f} "
          "(descriptive only: ANC rows have no meaningful time order)")
    print(f"Cook's D warning threshold 4/n = {threshold:.5f}")
    print("Largest Cook's D values (row index, value):")
    show_publication_table(top_influential.round(5).rename_axis("row_index").reset_index(name="cooks_d"), caption="Q8c largest Cook’s distance values", note="Influential observations are flagged for diagnostic review; they are not automatically excluded.", name="q8c_cooks_distance")
    record("Q8c", {
        "durbin_watson": float(durbin_watson(residuals)),
        "cooks_threshold": float(threshold),
        "top_cooks": [
            {"row_index": str(index), "cooks_d": float(value)}
            for index, value in top_influential.items()
        ],
    })
''').strip() + "\n"

CODE["q8d"] = dedent(r'''
    formula_extended = formula_base + (
        " + C(facility_type, Treatment(reference='Urban'))"
    )
    model_extended = smf.ols(formula_extended, data=anc_model).fit()
    anova_models = sm.stats.anova_lm(model_multi, model_extended)
    print("Nested-model comparison (base vs + facility_type):")
    show_publication_table(anova_models, caption="STAT 8100 anova models", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="anova_models", index=True)
    print(f"AIC base = {model_multi.aic:.2f}")
    print(f"AIC extended = {model_extended.aic:.2f}")
    print(f"Adjusted R2 base = {model_multi.rsquared_adj:.4f}")
    print(f"Adjusted R2 extended = {model_extended.rsquared_adj:.4f}")
    print(f"Complete-case n used for both models = {int(model_multi.nobs)}")
    record("Q8d", {
        "f_statistic": float(anova_models.loc[1, "F"]),
        "p_value": float(anova_models.loc[1, "Pr(>F)"]),
        "df_diff": int(anova_models.loc[1, "df_diff"]),
        "aic_base": float(model_multi.aic),
        "aic_extended": float(model_extended.aic),
        "adj_r2_base": float(model_multi.rsquared_adj),
        "adj_r2_extended": float(model_extended.rsquared_adj),
        "n": int(model_multi.nobs),
    })
''').strip() + "\n"

CODE["q8e"] = dedent(r'''
    hypothetical = pd.DataFrame({
        "gest_age": [39.0], "bmi": [22.0], "iptp3": ["Yes"], "anc_visits": [5],
    })
    prediction = model_multi.get_prediction(hypothetical).summary_frame(alpha=0.05)
    hypothetical_with_facility = hypothetical.copy()
    hypothetical_with_facility["facility_type"] = "Urban"
    prediction_urban = model_extended.get_prediction(
        hypothetical_with_facility
    ).summary_frame(alpha=0.05)
    print("Model without facility type (Q8b):")
    show_publication_table(prediction, caption="STAT 8100 prediction", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="prediction", index=False)
    print("\nModel with facility type, assuming Urban (Q8d):")
    show_publication_table(prediction_urban, caption="STAT 8100 prediction urban", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="prediction_urban", index=False)
    record("Q8e", {
        "model_without_facility": prediction.iloc[0].to_dict(),
        "model_with_facility_urban": prediction_urban.iloc[0].to_dict(),
    })
''').strip() + "\n"

CODE["q9"] = dedent(r'''
    logit_df = anc.dropna(subset=["anaemia"]).copy()
    logit_df["anaemia"] = logit_df["anaemia"].astype(int)
    model_logit = smf.logit(
        "preterm ~ age + anaemia + anc_visits", data=logit_df
    ).fit(disp=False)
    logit_ci = model_logit.conf_int()
    logit_terms = pd.DataFrame({
        "term": model_logit.params.index,
        "coefficient": model_logit.params.values,
        "std_error": model_logit.bse.values,
        "odds_ratio": np.exp(model_logit.params.values),
        "or_ci_low": np.exp(logit_ci.iloc[:, 0].values),
        "or_ci_high": np.exp(logit_ci.iloc[:, 1].values),
        "p_value": model_logit.pvalues.values,
    })
    scenarios = pd.DataFrame({
        "age": [25.0, 25.0], "anaemia": [0, 1], "anc_visits": [4.0, 4.0],
    })
    scenario_probabilities = model_logit.predict(scenarios)

    visits_grid = np.arange(1, 11, dtype=float)
    curve = pd.DataFrame({
        "anc_visits": np.tile(visits_grid, 2),
        "anaemia": np.repeat([0, 1], visits_grid.size),
        "age": 25.0,
    })
    curve["predicted_probability"] = model_logit.predict(curve)
    sns.lineplot(data=curve, x="anc_visits", y="predicted_probability",
                 hue="anaemia", marker="o")
    plt.title("Model-based preterm probability by ANC visits and anaemia (age = 25)")
    plt.ylabel("Predicted probability")
    plt.tight_layout()
    show_output(plt.gcf(), "q9_logistic_probability")
    plt.close("all")

    show_publication_table(logit_terms, caption="STAT 8100 logit terms", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="logit_terms", index=False)
    print(f"Pseudo R-squared = {model_logit.prsquared:.4f}; n = {int(model_logit.nobs)}")
    for label, probability in zip(["No anaemia", "Anaemia"], scenario_probabilities):
        print(f"{label}: predicted probability = {probability:.4f}")
    record("Q9", {
        "terms": logit_terms.to_dict(orient="records"),
        "pseudo_r_squared": float(model_logit.prsquared),
        "n": int(model_logit.nobs),
        "scenario_probabilities": {
            "no_anaemia": float(scenario_probabilities.iloc[0]),
            "anaemia": float(scenario_probabilities.iloc[1]),
        },
    })
''').strip() + "\n"

CODE["q10a"] = dedent(r'''
    n_surv = int(surv.shape[0])
    events = int(surv["readmitted"].sum())
    censored = int(n_surv - events)
    censoring_proportion = censored / n_surv
    median_follow_up = float(surv["time_days"].median())
    print(f"Participants: {n_surv}")
    print(f"Readmission events: {events}")
    print(f"Censored: {censored} ({censoring_proportion * 100:.1f}%)")
    print(f"Median observed follow-up time: {median_follow_up:.1f} days")
    print("Median observed follow-up is NOT the same as median survival time.")
    record("Q10a", {
        "participants": n_surv, "events": events, "censored": censored,
        "censoring_proportion": float(censoring_proportion),
        "median_observed_follow_up": median_follow_up,
    })
''').strip() + "\n"

CODE["q10b"] = dedent(r'''
    km_all = SurvfuncRight(surv["time_days"], surv["readmitted"])
    km_times = km_all.surv_times
    km_probs = km_all.surv_prob
    km_se = km_all.surv_prob_se


    def km_survival_at(time_point):
        idx = int(np.searchsorted(km_times, time_point, side="right")) - 1
        return 1.0 if idx < 0 else float(km_probs[idx]), idx


    def km_loglog_ci(time_point):
        probability, idx = km_survival_at(time_point)
        if idx < 0:
            return 1.0, 1.0
        se = float(km_se[idx])
        if probability <= 0 or probability >= 1:
            return probability, probability
        factor = 1.96 * se / (probability * np.log(probability))
        return (float(probability ** np.exp(-factor)),
                float(probability ** np.exp(factor)))


    s90, _ = km_survival_at(90)
    s180, _ = km_survival_at(180)
    ci90 = km_loglog_ci(90)
    ci180 = km_loglog_ci(180)
    try:
        median_survival = float(km_all.quantile(0.5))
        median_ci_raw = km_all.quantile_ci(0.5)
        median_ci = [float(v) for v in median_ci_raw]
    except Exception as exc:  # pragma: no cover - depends on follow-up
        median_survival = None
        median_ci = None

    lower = np.array([km_loglog_ci(float(t))[0] for t in km_times])
    upper = np.array([km_loglog_ci(float(t))[1] for t in km_times])
    fig, (ax, risk_ax) = plt.subplots(
        2, 1, figsize=(9, 6.5), sharex=True,
        gridspec_kw={"height_ratios": [3, 1]},
    )
    ax.step(np.r_[0, km_times], np.r_[1, km_probs], where="post",
            color="#0b4f8a", label="Kaplan-Meier")
    ax.fill_between(np.r_[0, km_times], np.r_[1, lower], np.r_[1, upper],
                    step="post", alpha=0.18, color="#0b4f8a",
                    label="95% pointwise CI")
    ax.set_ylim(0, 1.02)
    ax.set_ylabel("Survival probability")
    ax.set_title("Kaplan-Meier estimate of post-partum readmission-free survival")
    ax.legend(loc="lower left")

    risk_times = [0, 90, 180, 270, 365]
    at_risk = [int((surv["time_days"] >= t).sum()) for t in risk_times]
    risk_ax.set_axis_off()
    table = risk_ax.table(
        cellText=[["t (days)"] + [str(t) for t in risk_times],
                  ["at risk"] + [str(v) for v in at_risk]],
        cellLoc="center", loc="top",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.6)
    plt.tight_layout()
    show_output(plt.gcf(), "q10b_kaplan_meier")
    plt.close("all")

    print(f"Survival at 90 days: {s90:.4f} (95% CI {ci90[0]:.4f} to {ci90[1]:.4f})")
    print(f"Survival at 180 days: {s180:.4f} (95% CI {ci180[0]:.4f} to {ci180[1]:.4f})")
    print(f"Median survival: {median_survival}")
    print("Number at risk at 0/90/180/270/365 days:", at_risk)
    record("Q10b", {
        "survival_90": s90, "ci_90": list(ci90),
        "survival_180": s180, "ci_180": list(ci180),
        "median_survival": median_survival, "median_ci": median_ci,
        "number_at_risk": dict(zip([str(t) for t in risk_times], at_risk)),
    })
''').strip() + "\n"

CODE["q10c"] = dedent(r'''
    strata = ["Anaemia", "No anaemia"]
    km_by_group = {
        group: SurvfuncRight(
            surv.loc[surv["anaemia"] == group, "time_days"],
            surv.loc[surv["anaemia"] == group, "readmitted"],
        )
        for group in strata
    }

    # Standard two-group log-rank test.
    event_times = np.sort(surv.loc[surv["readmitted"] == 1, "time_days"].unique())
    observed = expected = variance = 0.0
    for time_point in event_times:
        at_risk_all = int((surv["time_days"] >= time_point).sum())
        at_risk_a = int(((surv["time_days"] >= time_point) &
                         (surv["anaemia"] == "Anaemia")).sum())
        events_all = int(((surv["time_days"] == time_point) &
                          (surv["readmitted"] == 1)).sum())
        events_a = int(((surv["time_days"] == time_point) &
                        (surv["readmitted"] == 1) &
                        (surv["anaemia"] == "Anaemia")).sum())
        proportion = at_risk_a / at_risk_all
        observed += events_a
        expected += events_all * proportion
        if at_risk_all > 1:
            variance += (events_all * proportion * (1 - proportion) *
                         (at_risk_all - events_all) / (at_risk_all - 1))
    logrank_chi2 = (observed - expected) ** 2 / variance
    logrank_p = float(st.chi2.sf(logrank_chi2, df=1))

    fig, ax = plt.subplots(figsize=(9, 5.2))
    colors = {"Anaemia": "#b45309", "No anaemia": "#0b4f8a"}
    for group in strata:
        km = km_by_group[group]
        ax.step(np.r_[0, km.surv_times], np.r_[1, km.surv_prob], where="post",
                label=group, color=colors[group])
    ax.set(title="Kaplan-Meier curves by anaemia status",
           xlabel="Days post-partum", ylabel="Survival probability")
    ax.set_ylim(0, 1.02)
    ax.legend()
    plt.tight_layout()
    show_output(plt.gcf(), "q10c_km_by_anaemia")
    plt.close("all")

    print(f"Log-rank chi-square(1) = {logrank_chi2:.4f}, p = {logrank_p:.4g}")
    for group in strata:
        km = km_by_group[group]
        idx90 = int(np.searchsorted(km.surv_times, 90, side="right")) - 1
        n_group = int((surv["anaemia"] == group).sum())
        if idx90 >= 0:
            print(f"{group}: n = {n_group}, S(90) = {km.surv_prob[idx90]:.4f}")
        else:
            print(f"{group}: n = {n_group}, S(90) = not estimable before first event")
    record("Q10c", {
        "logrank_chi2": float(logrank_chi2), "logrank_p": logrank_p,
        "groups": strata,
        "median_survival": {
            group: (float(km_by_group[group].quantile(0.5))
                    if np.isfinite(km_by_group[group].quantile(0.5)) else None)
            for group in strata
        },
    })
''').strip() + "\n"

CODE["q10d"] = dedent(r'''
    total_person_time = float(surv["time_days"].sum())
    rate = events / total_person_time
    rate_per_1000 = rate * 1000
    rate_ci = (
        float(st.chi2.ppf(0.025, 2 * events) / (2 * total_person_time)),
        float(st.chi2.ppf(0.975, 2 * events + 2) / (2 * total_person_time)),
    )
    exponential_s90 = float(np.exp(-rate * 90))
    exponential_s180 = float(np.exp(-rate * 180))
    print(f"Events = {events}")
    print(f"Total person-time = {total_person_time:,.0f} person-days")
    print(f"Rate = {rate:.6f} per person-day = {rate_per_1000:.3f} per 1,000 person-days")
    print(f"Exact Poisson 95% CI = [{rate_ci[0]:.6f}, {rate_ci[1]:.6f}] per person-day")
    print(f"Exponential model S(90) = {exponential_s90:.4f}, "
          f"S(180) = {exponential_s180:.4f}")
    record("Q10d", {
        "events": events, "person_time_days": total_person_time,
        "rate_per_person_day": float(rate),
        "rate_per_1000_person_days": float(rate_per_1000),
        "ci_per_1000_person_days": [rate_ci[0] * 1000, rate_ci[1] * 1000],
        "exponential_s90": exponential_s90,
        "exponential_s180": exponential_s180,
    })
''').strip() + "\n"

CODE["q10e"] = dedent(r'''
    cox_design = pd.DataFrame({
        "anaemia": (surv["anaemia"] == "Anaemia").astype(float),
        "caesarean": (surv["delivery_mode"] == "Caesarean").astype(float),
        "age": surv["age"].astype(float),
    })
    cox_model = PHReg(
        endog=surv["time_days"].to_numpy(dtype=float),
        exog=cox_design.to_numpy(dtype=float),
        status=surv["readmitted"].to_numpy(dtype=int),
    ).fit()
    cox_ci = cox_model.conf_int()
    cox_terms = pd.DataFrame({
        "term": cox_design.columns,
        "coefficient": cox_model.params,
        "hazard_ratio": np.exp(cox_model.params),
        "hr_ci_low": np.exp(cox_ci[:, 0]),
        "hr_ci_high": np.exp(cox_ci[:, 1]),
        "p_value": cox_model.pvalues,
    })
    show_publication_table(cox_terms, caption="STAT 8100 cox terms", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="cox_terms", index=False)
    print("\nReference levels: anaemia = No anaemia; delivery_mode = Vaginal; "
          "age = per one-year increase.")
    record("Q10e", cox_terms.to_dict(orient="records"))
''').strip() + "\n"

CODE["q10f"] = dedent(r'''
    schoenfeld = pd.DataFrame(
        cox_model.schoenfeld_residuals, columns=cox_design.columns
    )
    schoenfeld["time_days"] = surv["time_days"].to_numpy()
    plot_data = schoenfeld.dropna(subset=list(cox_design.columns)).copy()
    plot_data["log_time"] = np.log(plot_data["time_days"])

    ph_rows = []
    for term in cox_design.columns:
        rho, p_value = st.spearmanr(plot_data[term], plot_data["log_time"])
        ph_rows.append({
            "term": term,
            "spearman_rho": float(rho),
            "p_value": float(p_value),
        })
    ph_tests = pd.DataFrame(ph_rows)
    reject, p_holm, _, _ = multipletests(ph_tests["p_value"], method="holm")
    ph_tests["p_holm"] = p_holm
    ph_tests["flag_ph_concern"] = reject

    fig, axes = plt.subplots(1, len(cox_design.columns), figsize=(13, 3.8))
    for axis, term in zip(np.atleast_1d(axes), cox_design.columns):
        axis.scatter(plot_data["log_time"], plot_data[term], alpha=0.5, s=18)
        slope, intercept = np.polyfit(plot_data["log_time"], plot_data[term], 1)
        x_line = np.linspace(plot_data["log_time"].min(),
                             plot_data["log_time"].max(), 50)
        axis.plot(x_line, intercept + slope * x_line, color="#dc2626")
        axis.set(title=f"Schoenfeld: {term}", xlabel="log(time)", ylabel="Residual")
    plt.tight_layout()
    show_output(plt.gcf(), "q10f_schoenfeld")
    plt.close("all")

    show_publication_table(ph_tests, caption="STAT 8100 ph tests", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="ph_tests", index=False)
    print("This is a Schoenfeld-residual screening test using statsmodels 0.15; "
          "it is an approximate Python diagnostic, not a definitive proportional-hazards test.")
    record("Q10f", ph_tests.to_dict(orient="records"))
''').strip() + "\n"

CODE["results"] = dedent(r'''
    print("MNH_VERIFIED_RESULTS_JSON:" +
          json.dumps(RESULTS, ensure_ascii=False, sort_keys=True, allow_nan=False))
''').strip() + "\n"

# Every non-setup cell depends on objects created by the setup cell.  A clear
# runtime error is preferable to a bare NameError when a learner copies only
# one question cell from the companion into a fresh Jupyter kernel.
SETUP_GUARD = dedent(r'''
    # Prerequisite: run the "Reusable setup" cell once in this kernel.
    try:
        record
    except NameError as exc:
        raise RuntimeError(
            "Run the 'Reusable setup' cell before this cell. It creates "
            "the selected datasets, RESULTS and record(); this question cell reuses them."
        ) from exc
''').strip() + "\n\n"

# Some question cells reuse fitted models or computed values from an earlier
# question. The notebook runs them in order, but a cell copied from the HTML
# companion needs a clear prerequisite error instead of a bare NameError.
CELL_PREREQUISITE_NAMES = {
    "q8c": (("q8b",), ("model_multi", "anc_model")),
    "q8d": (("q8b",), ("model_multi", "anc_model", "formula_base")),
    "q8e": (("q8b", "q8d"), ("model_multi", "model_extended")),
    "q10d": (("q10a",), ("events",)),
    "q10f": (("q10e",), ("cox_model", "cox_design")),
}


def _prerequisite_guard(source_cells, names):
    return dedent(f'''
        _required_cells = {source_cells!r}
        _required_names = {names!r}
        _missing = [name for name in _required_names if name not in globals()]
        if _missing:
            raise RuntimeError(
                "Run prerequisite code cell(s) " + ", ".join(_required_cells)
                + " before this cell. Missing objects: " + ", ".join(_missing)
            )
    ''').strip() + "\n\n"


_QUESTION_DATASET = {
    **{key: "anc" for key in (
        "q1a", "q1b", "q2b", "q2c", "q2d", "q3a", "q3b", "q3d",
        "q4", "q6", "q7a", "q7b", "q7c", "q8a", "q8b", "q8c",
        "q8d", "q8e", "q9",
    )},
    "q5": "bp",
    **{key: "survival" for key in ("q10a", "q10b", "q10c", "q10d", "q10e", "q10f")},
}

for _key in list(CODE):
    if _key != "setup":
        CODE[_key] = SETUP_GUARD + CODE[_key]
        if _key in CELL_PREREQUISITE_NAMES:
            _cells, _names = CELL_PREREQUISITE_NAMES[_key]
            CODE[_key] = _prerequisite_guard(_cells, _names) + CODE[_key]
        if _key in _QUESTION_DATASET:
            CODE[_key] = CODE[_key].replace(
                SETUP_GUARD,
                SETUP_GUARD + 'require_data("' + _QUESTION_DATASET[_key] + '")\n\n',
                1,
            )

# Which code cells appear inside each navigation card.
QUESTION_CODE = {
    "Q1a": ["q1a"], "Q1b": ["q1b"],
    "Q2a": [], "Q2b": ["q2b"], "Q2c": ["q2c"], "Q2d": ["q2d"],
    "Q3a": ["q3a"], "Q3b": ["q3b"], "Q3c": [], "Q3d": ["q3d"],
    "Q4a": [], "Q4b": ["q4"], "Q4c": [], "Q4d": [],
    "Q5a": [], "Q5b": ["q5"], "Q5c": [], "Q5d": [],
    "Q6a": ["q6"], "Q6b": [], "Q6c": [], "Q6d": [], "Q6e": [],
    "Q7a": ["q7a"], "Q7b": [], "Q7c": ["q7b"], "Q7d": ["q7c"],
    "Q8a": ["q8a"], "Q8b": ["q8b"], "Q8c": ["q8c"],
    "Q8d": ["q8d"], "Q8e": ["q8e"],
    "Q9a": ["q9"], "Q9b": [], "Q9c": [], "Q9d": [],
    "Q10a": ["q10a"], "Q10b": ["q10b"], "Q10c": ["q10c"],
    "Q10d": ["q10d"], "Q10e": ["q10e"], "Q10f": ["q10f"],
}

QUESTION_TITLES = {
    "Q1": "Probability and probability distributions",
    "Q2": "Descriptive statistics and correlation",
    "Q3": "Estimation and confidence intervals",
    "Q4": "Two-sample comparisons (IPTp3 and birthweight)",
    "Q5": "Paired data (blood pressure)",
    "Q6": "Comparing more than two groups (haemoglobin by facility)",
    "Q7": "Categorical data",
    "Q8": "Linear regression",
    "Q9": "Logistic regression",
    "Q10": "Survival analysis",
}
