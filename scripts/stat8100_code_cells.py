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
        var copy = actionButton("📋 Copy complete output", "Copy the complete question output", "question-output-copy", function () {
          var clone = area.cloneNode(true);
          var toolbar = clone.querySelector("[data-mnh-question-toolbar]");
          if (toolbar) { toolbar.remove(); }
          var plain = (clone.innerText || clone.textContent || "").trim();
          var rich = "<html><body>" + clone.innerHTML + "</body></html>";
          if (window.ClipboardItem && navigator.clipboard && navigator.clipboard.write) {
            navigator.clipboard.write([new ClipboardItem({
              "text/html": new Blob([rich], {type:"text/html"}),
              "text/plain": new Blob([plain], {type:"text/plain"})
            })]).then(function(){setLabel(copy,"✓ Copied");},function(){copyText(plain,copy);});
          } else { copyText(plain,copy); }
        });
        var exportButton = actionButton("⇩ Export complete output", "Export narrative, tables and figures as HTML", "question-output-export", function () {
          var clone = area.cloneNode(true);
          var toolbar = clone.querySelector("[data-mnh-question-toolbar]");
          if (toolbar) { toolbar.remove(); }
          var html = "<!doctype html><html><head><meta charset='utf-8'><title>STAT 8100 question output</title></head><body>" + clone.innerHTML + "</body></html>";
          download(html, "stat8100_question_output.html", "text/html;charset=utf-8", false);
          setLabel(exportButton, "✓ Exported");
        });
        bar.appendChild(copy);
        bar.appendChild(exportButton);
        area.insertBefore(bar, area.firstChild);
      }
      function scan() {
        [].forEach.call(document.querySelectorAll(".jp-OutputArea-output"), addOutputActions);
        [].forEach.call(document.querySelectorAll(".jp-Cell.jp-CodeCell"), function(cell) {
          addCellActions(cell);
          questionOutputActions(cell);
        });
      }
      scan();
      // Watch only newly-created/updated output cells. Existing action markers
      // prevent duplicate toolbars when JupyterLab re-renders the notebook.
      var observer = new MutationObserver(function(records) {
        records.forEach(function(record) {
          [].forEach.call(record.addedNodes || [], function(node) {
            if (!node || node.nodeType !== 1) { return; }
            if (node.matches && node.matches(".jp-Cell.jp-CodeCell")) {
              addCellActions(node);
              questionOutputActions(node);
            }
            if (node.querySelectorAll) {
              [].forEach.call(node.querySelectorAll(".jp-Cell.jp-CodeCell"), function(cell) {
                addCellActions(cell);
                questionOutputActions(cell);
              });
            }
          });
          var target = record.target && record.target.closest ? record.target.closest(".jp-Cell.jp-CodeCell") : null;
          if (target) { questionOutputActions(target); }
        });
      });
      observer.observe(document.body, {childList:true,subtree:true});
    })();
    """
    if _IN_NOTEBOOK:
        display({"text/plain": "All code cells and outputs have Copy/Export buttons.",
                 "text/html": _GLOBAL_ACTIONS_HTML}, raw=True)
        display({"application/javascript": _GLOBAL_ACTIONS_JS}, raw=True)

    import datetime
    import re
    import sys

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
    QUESTION_SUBIDS = [
        "Q1a", "Q1b", "Q2a", "Q2b", "Q2c", "Q2d", "Q3a", "Q3b", "Q3c", "Q3d",
        "Q4a", "Q4b", "Q4c", "Q4d", "Q5a", "Q5b", "Q5c", "Q5d",
        "Q6a", "Q6b", "Q6c", "Q6d", "Q6e", "Q7a", "Q7b", "Q7c", "Q7d",
        "Q8a", "Q8b", "Q8c", "Q8d", "Q8e", "Q9a", "Q9b", "Q9c", "Q9d",
        "Q10a", "Q10b", "Q10c", "Q10d", "Q10e", "Q10f",
    ]

    # Dataset identifiers are never question identifiers. The short registry keys
    # (anc/bp/survival) stay the keys used by the existing question cells; the
    # canonical file-level names resolve to the same entries.
    CANONICAL_DATASET_NAMES = {
        "anc": "anc_cohort",
        "bp": "bp_paired",
        "survival": "postpartum_survival",
    }
    EXTRA_DATASET_ALIASES = {
        "surv": "survival",
        "antenatal": "anc",
        "blood_pressure": "bp",
        "readmission": "survival",
    }
    SUPPORTED_EXTENSIONS = (".csv", ".xlsx", ".xls", ".parquet")
    PREVIEW_ROWS = 5


    class DatasetValidationError(ValueError):
        """Raised when a table is unsafe to register."""


    class DatasetNameConflict(ValueError):
        """Raised instead of silently overwriting an existing dataset."""


    class UnsupportedDatasetFormat(ValueError):
        """Raised for an extension the reader does not support."""


    class UploadUnavailable(RuntimeError):
        """Raised when no file-selection mechanism is available."""


    _DATASET_TOKEN = re.compile(r"[^0-9a-z]+")


    def _dataset_token(name):
        """Normalise a dataset name or file name to one stable token."""
        text = str(name).strip().lower()
        if "/" in text or "\\" in text:
            text = Path(text).stem
        elif re.search(r"\.[A-Za-z0-9]{1,8}$", text):
            text = Path(text).stem
        token = _DATASET_TOKEN.sub("_", text).strip("_")
        return token or "dataset"


    DATASET_ALIASES = {}
    for _short, _canonical in CANONICAL_DATASET_NAMES.items():
        for _name in (
            _short, _canonical, DATA_FILES[_short],
            f"{_short}.csv", f"{_canonical}.csv",
        ):
            DATASET_ALIASES[_dataset_token(_name)] = _short
    DATASET_ALIASES.update(EXTRA_DATASET_ALIASES)


    def _resolve_dataset_name(name):
        """Resolve any accepted spelling to the registry key, or raise clearly."""
        if name is None:
            raise TypeError(
                "A dataset name is required. Use require_data('anc_cohort') or "
                "require_data('postpartum_survival'); df is the active dataset only."
            )
        raw = str(name).strip()
        if not raw:
            raise ValueError("A non-empty dataset name is required.")
        token = _dataset_token(raw)
        for candidate in (raw.lower(), token):
            if candidate in DATASET_ALIASES:
                return DATASET_ALIASES[candidate]
            if candidate in DATASETS:
                return candidate
        return token


    _QUESTION_PATTERN = re.compile(
        r"^\s*[Qq]\s*([0-9]{1,2})\s*(?:[\(_\-\s]?\s*([A-Za-z]))?\s*[\)]?\s*$"
    )
    _SECRET_UPLOAD_STATE = {"last_error": None}
    _UPLOAD_ERRORS = []


    def normalise_question_code(question_id):
        """One canonical identifier for Q1, Q1a, Q1(a), Q1_a and Q1-a forms.

        Non-question keys such as ``"Audit"`` are returned unchanged. A missing
        subquestion letter is never inferred: Q9 and Q9c remain different keys.
        """
        if question_id is None:
            raise ValueError("A question identifier is required.")
        text = str(question_id).strip()
        if not text:
            raise ValueError("A non-empty question identifier is required.")
        match = _QUESTION_PATTERN.match(text)
        if not match:
            return text
        canonical = "Q" + str(int(match.group(1)))
        letter = match.group(2)
        if letter:
            canonical += letter.lower()
        return canonical


    normalize_question_code = normalise_question_code


    def question_parent_code(question_id):
        """Return Q10 for Q10a-f, Q9 for Q9c, and so on."""
        canonical = normalise_question_code(question_id)
        match = re.match(r"^(Q[0-9]{1,2})", canonical)
        return match.group(1) if match else canonical


    def set_questions(question_ids):
        """Replace the tracked parent-question list used by show_progress()."""
        global QUESTION_IDS
        cleaned = []
        for question_id in question_ids:
            canonical = normalise_question_code(question_id)
            parent = question_parent_code(canonical)
            if parent != canonical:
                canonical = parent
            if canonical not in cleaned:
                cleaned.append(canonical)
        if not cleaned:
            raise ValueError("set_questions() needs at least one question identifier.")
        QUESTION_IDS = cleaned
        return list(QUESTION_IDS)


    def _result_key(key):
        return normalise_question_code(key)


    def _clean_nan(value):
        """Replace every non-finite scalar with None and leave finite values alone."""
        if value is None or value is pd.NA or value is pd.NaT:
            return None
        if isinstance(value, float):
            return value if math.isfinite(value) else None
        if isinstance(value, np.floating):
            number = float(value)
            return number if math.isfinite(number) else None
        if isinstance(value, np.integer):
            return int(value)
        if isinstance(value, np.bool_):
            return bool(value)
        return value


    def jsonable(obj):
        """Convert pandas/numpy results into strictly JSON-safe Python values."""
        if obj is None or obj is pd.NA or obj is pd.NaT:
            return None
        if isinstance(obj, dict):
            return {str(key): jsonable(_clean_nan(value)) for key, value in obj.items()}
        if isinstance(obj, (set, frozenset)):
            return [jsonable(_clean_nan(value)) for value in sorted(obj, key=repr)]
        if isinstance(obj, (list, tuple)):
            return [jsonable(_clean_nan(value)) for value in obj]
        if isinstance(obj, pd.DataFrame):
            return jsonable(obj.to_dict(orient="records"))
        if isinstance(obj, pd.Series):
            return jsonable(obj.to_dict())
        if isinstance(obj, pd.Index):
            return [jsonable(_clean_nan(value)) for value in obj.tolist()]
        if isinstance(obj, np.ndarray):
            return jsonable(obj.tolist())
        if isinstance(obj, np.generic):
            return jsonable(obj.item())
        if isinstance(obj, complex):
            raise ValueError("Complex results are not JSON-serialisable.")
        if isinstance(obj, (pd.Timestamp, datetime.datetime, datetime.date, datetime.time)):
            return obj.isoformat()
        if isinstance(obj, Path):
            return str(obj)
        return _clean_nan(obj)


    RESULTS = {}
    PROGRESS = set()
    _EXPLICIT_PROGRESS = set()


    def record(key, value):
        """Store a result under one canonical question key.

        ``record("Q9(c)", value)`` and ``record("Q9_c", value)`` both update the
        single key ``RESULTS["Q9c"]``; repeated calls replace rather than duplicate.
        """
        canonical = _result_key(key)
        RESULTS[canonical] = jsonable(value)
        return RESULTS[canonical]


    def get_result(key, default=None):
        """Read a result using any accepted spelling of the same question code."""
        return RESULTS.get(_result_key(key), default)


    def show_progress(detail=False):
        """Print the parent-question progress bar used by the existing notebook."""
        bar = "".join("■" if q in PROGRESS else "□" for q in QUESTION_IDS)
        done = sum(q in PROGRESS for q in QUESTION_IDS)
        print(f"Progress: {bar}  {done}/{len(QUESTION_IDS)} questions covered")
        if detail:
            completed = sorted(
                code for code in PROGRESS
                if code not in QUESTION_IDS and question_parent_code(code) in QUESTION_IDS
            )
            print("Completed subquestions:", ", ".join(completed) if completed else "none")


    def mark_done(question_id):
        """Mark a question or subquestion complete without duplicating records."""
        canonical = normalise_question_code(question_id)
        parent = question_parent_code(canonical)
        PROGRESS.add(canonical)
        if parent != canonical:
            PROGRESS.add(parent)
        else:
            _EXPLICIT_PROGRESS.add(parent)
        show_progress()


    def mark_pending(question_id):
        """Reverse mark_done() for a question or subquestion."""
        canonical = normalise_question_code(question_id)
        parent = question_parent_code(canonical)
        PROGRESS.discard(canonical)
        if parent != canonical:
            _EXPLICIT_PROGRESS.discard(canonical)
            siblings_done = any(
                code not in (canonical, parent)
                and question_parent_code(code) == parent
                for code in PROGRESS
            )
            if parent not in _EXPLICIT_PROGRESS and not siblings_done:
                PROGRESS.discard(parent)
        else:
            _EXPLICIT_PROGRESS.discard(parent)
            for code in list(PROGRESS):
                if code != parent and question_parent_code(code) == parent:
                    PROGRESS.discard(code)
        show_progress()


    # ---------------------------------------------------------------------------
    # Dataset registry
    # ---------------------------------------------------------------------------

    _uploaded_frames = globals().get("dataframes")
    if not isinstance(_uploaded_frames, dict):
        _uploaded_frames = {}
    dataframes = _uploaded_frames
    DATASETS = {}
    DATA_PATHS = {}
    DATASET_METADATA = {}
    _active_name = None
    df = globals().get("df")
    EXPORT_DIR = Path(
        os.environ.get("MNH_EXPORT_DIR", str(Path.cwd() / "exports"))
    ).expanduser().resolve()


    def _available_dataset_text():
        if not DATASETS:
            return "none (upload or load a dataset first)"
        names = ", ".join(sorted(DATASETS))
        aliases = ", ".join(
            f"{alias}->{target}" for alias, target in sorted(DATASET_ALIASES.items())
            if target in DATASETS
        )
        return f"{names}; aliases: {aliases}" if aliases else names


    def _validate_dataframe(frame, name):
        """Reject empty, headerless or duplicate-column tables before registration."""
        if not isinstance(frame, pd.DataFrame):
            raise DatasetValidationError(
                f"Dataset {name!r} must be a pandas DataFrame, got {type(frame).__name__}."
            )
        columns = [str(column).strip() for column in frame.columns]
        if not columns:
            raise DatasetValidationError(f"Dataset {name!r} has no columns.")
        if frame.shape[0] == 0:
            raise DatasetValidationError(f"Dataset {name!r} has headers but no data rows.")
        duplicates = sorted({column for column in columns if columns.count(column) > 1})
        if duplicates:
            raise DatasetValidationError(
                f"Dataset {name!r} has duplicate column names: {duplicates}. "
                "Rename the duplicated columns before registering the file."
            )
        missing_headers = [
            column for column in columns
            if not column or column.lower().startswith("unnamed:")
        ]
        if missing_headers:
            raise DatasetValidationError(
                f"Dataset {name!r} has missing headers ({missing_headers}). "
                "Give every column a header before registering the file."
            )


    def prepare_frame(key, frame, require_schema=True):
        """Validate and standardise a DataFrame already loaded by the shared uploader."""
        key = _resolve_dataset_name(key)
        if not isinstance(frame, pd.DataFrame):
            raise DatasetValidationError(
                f"The reader did not return a pandas DataFrame for {key!r}."
            )
        frame = frame.copy()
        frame.columns = [str(column).strip() for column in frame.columns]
        empty_unnamed = [
            position for position, column in enumerate(frame.columns)
            if column.lower().startswith("unnamed:")
            and frame.iloc[:, position].isna().all()
        ]
        if empty_unnamed:
            keep = [
                position for position in range(frame.shape[1])
                if position not in empty_unnamed
            ]
            frame = frame.iloc[:, keep]
        _validate_dataframe(frame, key)
        required = REQUIRED_COLUMNS.get(key)
        if required and require_schema:
            missing = sorted(required - set(frame.columns))
            if missing:
                raise ValueError(
                    f"{DATA_FILES.get(key, key)} is missing required {key} dataset columns: "
                    f"{', '.join(missing)}."
                )
        for column in frame.select_dtypes(include=["object", "string"]).columns:
            frame[column] = frame[column].str.strip()
        for column in NUMERIC_COLUMNS.get(key, []):
            if column in frame.columns:
                frame[column] = pd.to_numeric(frame[column], errors="coerce")
        return frame


    def _remember_dataset(key, frame, *, source, format=None, aliases=None):
        source_text = str(source) if source is not None else "memory"
        canonical = CANONICAL_DATASET_NAMES.get(key, key)
        alias_list = list(aliases or [])
        for alias, target in DATASET_ALIASES.items():
            if target == key and alias not in alias_list:
                alias_list.append(alias)
        DATASET_METADATA[key] = {
            "name": key,
            "canonical": canonical,
            "original_name": Path(source_text).name if source is not None else str(key),
            "source": source_text,
            "format": format or (Path(source_text).suffix.lower().lstrip(".")
                                 if "." in Path(source_text).suffix else "dataframe"),
            "rows": int(frame.shape[0]),
            "columns": int(frame.shape[1]),
            "column_names": [str(column) for column in frame.columns],
            "registered_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "aliases": tuple(alias_list),
            "dtypes": {str(column): str(dtype) for column, dtype in frame.dtypes.items()},
            "missing_cells": int(frame.isna().sum().sum()),
        }


    def _sync_legacy_aliases():
        """Keep anc/bp/surv and df pointing at their explicit registry entries."""
        global df
        for short in ("anc", "bp", "survival"):
            globals()[short] = DATASETS.get(short)
        globals()["surv"] = DATASETS.get("survival")
        if _active_name and _active_name in DATASETS:
            df = DATASETS[_active_name]


    def set_active(name):
        """Explicitly select the active dataset (the only operation that changes df)."""
        global _active_name
        key = _resolve_dataset_name(name)
        if key not in DATASETS:
            raise KeyError(
                f"Dataset {name!r} is not registered. Available: {_available_dataset_text()}"
            )
        _active_name = key
        _sync_legacy_aliases()
        print(f"Active dataset: {_active_name} {DATASETS[_active_name].shape}")
        return DATASETS[_active_name]


    def register_dataset(name, frame, *, source=None, replace=False, activate=None,
                         copy=False, aliases=None, format=None):
        """Register one DataFrame under a stable dataset name.

        The registry never overwrites an existing dataset unless ``replace=True``.
        Explicit lookups through require_data() are independent of the active dataset.
        """
        global _active_name
        key = _resolve_dataset_name(name)
        stored = prepare_frame(key, frame, require_schema=False)
        if copy:
            stored = stored.copy(deep=True)
        if key in DATASETS and not replace:
            raise DatasetNameConflict(
                f"Dataset {key!r} is already registered from "
                f"{DATASET_METADATA.get(key, {}).get('source')!r}. "
                "Pass replace=True only when you intend to replace it."
            )
        DATASETS[key] = stored
        if source is not None:
            DATA_PATHS[key] = Path(str(source).replace("upload:", ""))
        _remember_dataset(key, stored, source=source, format=format, aliases=aliases)
        if activate is None:
            activate = _active_name is None
        if activate:
            _active_name = key
        if source is not None:
            dataframes[Path(str(source).replace("upload:", "")).name] = stored
        _sync_legacy_aliases()
        return key


    def require_data(name, *, copy=False):
        """Return exactly the requested dataset, never the active substitute."""
        key = _resolve_dataset_name(name)
        if key not in DATASETS:
            expected = DATA_FILES.get(key, key)
            raise RuntimeError(
                f"This question requires {expected}, which is not loaded. "
                f"Available: {_available_dataset_text()}. "
                "Use the dataset uploader in the initialisation cell, then rerun "
                "this question."
            )
        frame = DATASETS[key]
        return frame.copy(deep=True) if copy else frame


    def require_columns(dataset, columns, *, raise_error=True):
        """Validate required variables before analysis; return the named dataset."""
        frame = require_data(dataset)
        wanted = [columns] if isinstance(columns, str) else list(columns)
        missing = [column for column in wanted if column not in frame.columns]
        if missing:
            message = (
                f"Dataset {dataset!r} is missing required column(s): {missing}. "
                f"Available columns: {list(frame.columns)}"
            )
            if raise_error:
                raise KeyError(message)
            return missing
        return frame


    def list_data():
        """Print and return a metadata table for every registered dataset."""
        rows = []
        for key, meta in DATASET_METADATA.items():
            row = dict(meta)
            row["active"] = key == _active_name
            rows.append(row)
        table = pd.DataFrame(rows)
        if table.empty:
            print("No datasets registered. Use upload_data() or load_data(path).")
        else:
            columns = [
                column for column in
                ("name", "rows", "columns", "format", "active", "source", "registered_at")
                if column in table.columns
            ]
            print(table[columns].to_string(index=False))
        return table


    def dataset_summary(name=None):
        """Return a metadata table, or a detailed summary for one dataset."""
        if name is None:
            return list_data()
        key = _resolve_dataset_name(name)
        frame = require_data(key)
        summary = {
            "name": key,
            "shape": tuple(frame.shape),
            "columns": list(frame.columns),
            "dtypes": {str(column): str(dtype) for column, dtype in frame.dtypes.items()},
            "missing_cells": int(frame.isna().sum().sum()),
            "duplicate_rows": int(frame.duplicated().sum()),
            "metadata": dict(DATASET_METADATA.get(key, {})),
        }
        print(f"Dataset: {key}")
        print(f"Shape: {frame.shape[0]} rows x {frame.shape[1]} columns")
        print(f"Missing cells: {summary['missing_cells']}; "
              f"duplicate rows: {summary['duplicate_rows']}")
        print("Columns:", ", ".join(str(column) for column in frame.columns))
        return summary


    def remove_data(name, *, missing_ok=False):
        """Remove one dataset without touching the others."""
        global _active_name
        key = _resolve_dataset_name(name)
        if key not in DATASETS:
            if missing_ok:
                return False
            raise KeyError(
                f"Dataset {name!r} is not registered. Available: {_available_dataset_text()}"
            )
        DATASETS.pop(key, None)
        DATASET_METADATA.pop(key, None)
        DATA_PATHS.pop(key, None)
        if _active_name == key:
            _active_name = next(iter(DATASETS), None)
        _sync_legacy_aliases()
        print(f"Removed dataset: {key}")
        return True


    def pick_data(name=None, *, copy=False, activate=True):
        """Select a registered dataset explicitly; no upload dialog is opened."""
        if name is None:
            if not DATASETS:
                raise KeyError("No datasets are registered. Use upload_data() or load_data(path).")
            if _active_name is None:
                set_active(next(iter(DATASETS)))
            print(f"Active dataset remains: {_active_name}")
            return require_data(_active_name, copy=copy)
        if activate:
            set_active(name)
        return require_data(name, copy=copy)


    def add_data(name, data=None, *, replace=False, activate=True):
        """Add a DataFrame or file under a name; flexible backward-compatible form."""
        if isinstance(name, pd.DataFrame) and data is None:
            inferred = name.attrs.get("name") or _active_name
            if not inferred:
                raise ValueError("add_data(DataFrame) needs a name; use add_data('name', frame).")
            return register_dataset(inferred, name, replace=replace, activate=activate)
        if isinstance(name, pd.DataFrame) and isinstance(data, (str, Path)):
            name, data = data, name
        if data is None:
            loaded = load_data(name, replace=replace, activate=activate)
            return next(iter(loaded), None)
        if isinstance(data, (str, Path)):
            loaded = load_data(data, names=[name], replace=replace, activate=activate)
            return next(iter(loaded), None)
        return register_dataset(name, data, replace=replace, activate=activate)


    active_data = lambda copy=False: require_data(_active_name, copy=copy)


    # ---------------------------------------------------------------------------
    # File readers and direct-path loading
    # ---------------------------------------------------------------------------

    def _read_csv_source(source):
        return pd.read_csv(
            source,
            keep_default_na=False,
            na_values=["", "NA", "N/A", "NaN", "nan", "null", "NULL"],
        )


    def _read_excel_source(source):
        try:
            return pd.read_excel(source)
        except ImportError as exc:
            raise DatasetValidationError(
                "Reading Excel files needs openpyxl for .xlsx and xlrd for .xls. "
                "Install with: pip install openpyxl xlrd"
            ) from exc


    def _read_parquet_source(source):
        try:
            return pd.read_parquet(source)
        except ImportError as exc:
            raise DatasetValidationError(
                "Reading Parquet files needs an engine such as pyarrow. "
                "Install with: pip install pyarrow"
            ) from exc


    def _frame_from_source(source, filename):
        suffix = Path(str(filename)).suffix.lower()
        if suffix == ".csv":
            return _read_csv_source(source)
        if suffix in (".xlsx", ".xls"):
            return _read_excel_source(source)
        if suffix == ".parquet":
            return _read_parquet_source(source)
        raise UnsupportedDatasetFormat(
            f"Unsupported file type {suffix or '(none)'!r} for {filename!r}. "
            f"Supported types: {', '.join(SUPPORTED_EXTENSIONS)}."
        )


    def read_dataset(path):
        """Read one CSV, XLSX, XLS or Parquet file without registering it."""
        path = Path(path).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"Dataset file not found: {path}")
        frame = _frame_from_source(path, path.name)
        key = _identify_dataset(path.name, frame.columns)
        if key is None:
            key = _dataset_token(path.name)
        return prepare_frame(key, frame)


    def _identify_dataset(path, columns):
        """Identify a known teaching dataset from its filename or columns."""
        token = _dataset_token(path)
        if token in DATASET_ALIASES:
            return DATASET_ALIASES[token]
        columns = set(columns)
        signatures = {
            "anc": {"birthweight", "gest_age", "iptp3", "preterm", "low_bw"},
            "bp": {"sbp_booking", "sbp_36wk"},
            "survival": {"time_days", "readmitted", "delivery_mode"},
        }
        matches = [key for key, required in signatures.items() if required.issubset(columns)]
        return matches[0] if len(matches) == 1 else None


    def _unique_dataset_name(key):
        if key not in DATASETS:
            return key
        number = 2
        while f"{key}_{number}" in DATASETS:
            number += 1
        return f"{key}_{number}"


    def _preview_frame(frame, key):
        preview = frame.head(PREVIEW_ROWS)
        print(f"\nPreview: {key} ({frame.shape[0]} rows x {frame.shape[1]} columns)")
        if _IN_NOTEBOOK:
            try:
                display(preview)
                return
            except Exception:
                pass
        print(preview.to_string(index=False))


    def _register_loaded_frame(key, frame, *, source, replace=False, activate=False):
        if key in DATASETS and not replace:
            key = _unique_dataset_name(key)
        return register_dataset(
            key, frame, source=source, replace=replace, activate=activate
        )


    def load_data(*paths, names=None, replace=False, activate=False, preview=True):
        """Load one or more files by path and register each independently.

        Returns a dictionary mapping registered dataset names to DataFrames. A
        failed file is reported separately and never replaces a successful one.
        """
        flat = []
        for item in paths:
            if isinstance(item, (list, tuple, set)):
                flat.extend(item)
            else:
                flat.append(item)
        if not flat:
            raise ValueError("load_data() needs at least one file path or directory.")
        if names is None:
            name_list = None
        elif isinstance(names, str):
            name_list = [names]
        else:
            name_list = list(names)
        if name_list is not None and len(name_list) != len(flat):
            raise ValueError("names must contain one name for each path.")

        expanded = []
        for path in flat:
            path = Path(path).expanduser()
            if path.is_dir():
                found = sorted(
                    child for child in path.iterdir()
                    if child.is_file() and child.suffix.lower() in SUPPORTED_EXTENSIONS
                )
                expanded.extend(found if found else [path])
            else:
                expanded.append(path)

        loaded = {}
        failures = []
        for index, path in enumerate(expanded):
            requested_name = (
                name_list[index] if name_list is not None and index < len(name_list)
                else None
            )
            try:
                frame = _frame_from_source(path, path.name)
                identified = _identify_dataset(path.name, frame.columns)
                key = (
                    _resolve_dataset_name(requested_name) if requested_name is not None
                    else (identified or _dataset_token(path.name))
                )
                frame = prepare_frame(key, frame)
                registered = _register_loaded_frame(
                    key, frame, source=path, replace=replace, activate=activate
                )
                loaded[registered] = DATASETS[registered]
                print(f"Loaded {path.name} as {registered} {frame.shape}")
                if preview:
                    _preview_frame(frame, registered)
            except Exception as exc:
                failures.append((str(path), type(exc).__name__, str(exc)))
                print(f"FAILED {path}: {type(exc).__name__}: {exc}")

        print(f"\nLoaded {len(loaded)} file(s): "
              f"{', '.join(loaded) if loaded else 'none'}")
        if failures:
            print(f"Failed {len(failures)} file(s):")
            for path_text, kind, message in failures:
                print(f"  - {path_text}: {kind}: {message}")
        return loaded


    def load_csv(key):
        """Read a bundled CSV while preserving the literal education level 'None'."""
        path = DATA_PATHS[key]
        return prepare_frame(key, _read_csv_source(path))


    def resolve_data_paths(required=None):
        """Find the three bundled CSVs without opening any desktop dialog."""
        required = dict(DATA_FILES if required is None else required)
        candidates = []
        env_dir = os.environ.get("MNH_DATA_DIR")
        if env_dir:
            candidates.append(Path(env_dir).expanduser().resolve())
        here = Path.cwd().resolve()
        for _ in range(8):
            candidates.extend([
                here / "frontend" / "resources" / "samples",
                here / "resources" / "samples",
                here / "samples",
                here,
            ])
            here = here.parent
        seen = set()
        for candidate in candidates:
            if candidate in seen:
                continue
            seen.add(candidate)
            if candidate.is_dir() and all((candidate / name).is_file()
                                          for name in required.values()):
                return {key: (candidate / name).resolve() for key, name in required.items()}
        raise FileNotFoundError(
            "Could not find anc_cohort.csv, bp_paired.csv and postpartum_survival.csv. "
            "Run from the project folder, set MNH_DATA_DIR to their folder, call "
            "load_data('path/to/file.csv'), or use upload_data() in a Jupyter notebook."
        )


    def load_bundled_data(*, replace=False, activate=True, preview=False):
        """Explicitly load the three bundled teaching CSVs from disk."""
        paths = resolve_data_paths()
        loaded = {}
        for key, path in paths.items():
            if key in DATASETS and not replace:
                loaded[key] = DATASETS[key]
                continue
            frame = prepare_frame(key, _read_csv_source(path))
            registered = register_dataset(
                key, frame, source=path, replace=replace, activate=activate
            )
            loaded[registered] = DATASETS[registered]
            if preview:
                _preview_frame(frame, registered)
        return loaded


    # ---------------------------------------------------------------------------
    # Adaptive notebook uploader
    # ---------------------------------------------------------------------------

    def detect_notebook_environment():
        """Return a best-effort frontend label for uploader diagnostics."""
        if "google.colab" in sys.modules or os.environ.get("COLAB_GPU"):
            return "colab"
        if os.environ.get("VSCODE_PID") or os.environ.get("VSCODE_CWD"):
            return "vscode"
        if not _IN_NOTEBOOK:
            return "terminal"
        try:
            shell = get_ipython()
        except NameError:
            return "terminal"
        name = type(shell).__name__.lower() if shell is not None else ""
        if "terminal" in name:
            return "terminal"
        if "colab" in name:
            return "colab"
        return "jupyter"


    def uploader_status():
        """Report which upload mechanisms are usable in the current kernel."""
        environment = detect_notebook_environment()
        try:
            import ipywidgets  # noqa: F401
            widgets_ok = True
        except Exception:
            widgets_ok = False
        tkinter_ok = False
        try:
            import tkinter as tk
            root = tk.Tk()
            root.withdraw()
            root.destroy()
            tkinter_ok = True
        except Exception:
            tkinter_ok = False
        status = {
            "environment": environment,
            "notebook": _IN_NOTEBOOK,
            "ipywidgets": widgets_ok,
            "tkinter_desktop": tkinter_ok,
            "colab_files": "google.colab" in sys.modules,
            "last_error": _SECRET_UPLOAD_STATE["last_error"],
        }
        print("Uploader status:")
        for key, value in status.items():
            print(f"  {key}: {value}")
        return status


    def _upload_widget_instruction():
        return (
            "Select one or more CSV, XLSX, XLS or Parquet files with the control below. "
            "Each file is registered independently; use require_data(name) in the question cell."
        )


    def _normalise_upload_items(value):
        if isinstance(value, dict):
            return [{"name": name, **(item if isinstance(item, dict) else {})}
                    for name, item in value.items()]
        if isinstance(value, (tuple, list)):
            return list(value)
        return []


    def register_uploaded_files(upload_items, *, replace=False, preview=False):
        """Validate selected files and register each safe success independently."""
        global _UPLOAD_ERRORS
        staged = []
        errors = []
        seen = set()
        for item in _normalise_upload_items(upload_items):
            name = str(item.get("name") or item.get("metadata", {}).get("name") or "upload.csv")
            suffix = Path(name).suffix.lower()
            if suffix not in SUPPORTED_EXTENSIONS:
                errors.append(f"{name}: choose a CSV, Excel or Parquet file.")
                continue
            raw = item.get("content", b"")
            if hasattr(raw, "tobytes"):
                raw = raw.tobytes()
            raw = bytes(raw)
            if not raw:
                errors.append(f"{name}: the selected file is empty.")
                continue
            try:
                stream = io.BytesIO(raw)
                if suffix == ".csv":
                    frame = pd.read_csv(stream)
                elif suffix in (".xlsx", ".xls"):
                    frame = pd.read_excel(stream)
                else:
                    frame = _read_parquet_source(stream)
                identified = _identify_dataset(name, frame.columns)
                key = identified or _dataset_token(name)
                if key in seen or (key in DATASETS and not replace):
                    errors.append(
                        f"{name}: dataset {key!r} is already selected or registered. "
                        "Remove the duplicate selection and try again."
                    )
                    continue
                seen.add(key)
                staged.append((key, name, prepare_frame(key, frame)))
            except Exception as exc:
                errors.append(f"{name}: {type(exc).__name__}: {exc}")

        if not staged:
            message = "; ".join(errors) or "Select at least one CSV, Excel or Parquet dataset."
            _SECRET_UPLOAD_STATE["last_error"] = message
            _UPLOAD_ERRORS[:] = errors
            raise ValueError(message)

        for key, name, frame in staged:
            register_dataset(
                key, frame, source=f"upload:{name}", replace=replace, activate=False
            )
            if preview:
                _preview_frame(frame, key)
        if _active_name is None:
            set_active(staged[0][0])
        _SECRET_UPLOAD_STATE["last_error"] = None
        _UPLOAD_ERRORS[:] = errors
        return staged


    def _show_dataset_upload(change):
        with _UPLOAD_STATUS:
            _UPLOAD_STATUS.clear_output()
            try:
                staged = register_uploaded_files(change["new"], preview=True)
                print("Registered dataset(s):")
                for key, name, frame in staged:
                    print(f"  ✓ {key}: {name} — {len(frame):,} rows × {len(frame.columns):,} columns")
                for message in _UPLOAD_ERRORS:
                    print(f"  ! {message}")
                print("You can now run any Q1–Q10 analysis cell.")
            except Exception as exc:
                print(f"Upload not registered: {exc}")


    def _display_widget_uploader(*, replace=False, preview=True):
        try:
            import ipywidgets as widgets
            from IPython.display import display
        except Exception as exc:
            raise UploadUnavailable(
                "ipywidgets is not available. Install it with: pip install ipywidgets, "
                "or call load_data('path/to/file.csv') instead."
            ) from exc

        uploader = widgets.FileUpload(
            accept=".csv,.xlsx,.xls,.parquet",
            multiple=True,
            description="Upload datasets",
            style={"button_color": "#176b45"},
            layout=widgets.Layout(width="100%"),
        )
        output = widgets.Output()
        status = widgets.HTML(_upload_widget_instruction())
        state = {"busy": False}

        def handle(change):
            if change.get("name") != "value" or state["busy"]:
                return
            state["busy"] = True
            try:
                with output:
                    output.clear_output()
                    _show_dataset_upload(change)
                uploader.value = ()
            finally:
                state["busy"] = False

        uploader.observe(handle, names="value")
        display(widgets.VBox([status, uploader, output]))
        print("Uploader ready. If the widget is blank, use load_data('path/to/file.csv').")
        return uploader


    def _process_uploaded_items(items, *, replace=False, preview=True):
        try:
            staged = register_uploaded_files(items, replace=replace, preview=preview)
        except ValueError as exc:
            print(f"Upload not registered: {exc}")
            return {}
        loaded = {key: DATASETS[key] for key, _name, _frame in staged}
        print(f"\nUploaded {len(loaded)} file(s): "
              f"{', '.join(loaded) if loaded else 'none'}")
        if _UPLOAD_ERRORS:
            print(f"Failed {len(_UPLOAD_ERRORS)} file(s):")
            for message in _UPLOAD_ERRORS:
                print(f"  - {message}")
        return loaded


    def _tk_pick_files(title="Select one or more datasets"):
        try:
            import tkinter as tk
            from tkinter import filedialog
        except ImportError as exc:
            raise UploadUnavailable(
                "The desktop Tk file dialog is unavailable in this Python kernel."
            ) from exc
        try:
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            root.update()
            selected = filedialog.askopenfilenames(
                parent=root,
                title=title,
                filetypes=[
                    ("Data files", "*.csv *.xlsx *.xls *.parquet"),
                    ("CSV files", "*.csv"),
                    ("Excel files", "*.xlsx *.xls"),
                    ("Parquet files", "*.parquet"),
                    ("All files", "*.*"),
                ],
            )
            root.attributes("-topmost", False)
            root.destroy()
        except Exception as exc:
            raise UploadUnavailable(
                f"The desktop Tk file dialog could not open: {exc}. "
                "This is expected in remote or headless kernels; use upload_data() "
                "with ipywidgets or call load_data('path/to/file.csv')."
            ) from exc
        return [str(item) for item in selected]


    def upload_data(*, names=None, replace=False, preview=True):
        """Open the best available file picker and register selected datasets."""
        environment = detect_notebook_environment()
        widget_error = None

        if environment == "colab":
            try:
                from google.colab import files as colab_files
                uploaded = colab_files.upload()
                items = [
                    {"name": filename, "content": content}
                    for filename, content in uploaded.items()
                ]
                return _process_uploaded_items(items, replace=replace, preview=preview)
            except Exception as exc:
                widget_error = f"Colab upload unavailable: {exc}"

        if environment != "terminal":
            try:
                return _display_widget_uploader(replace=replace, preview=preview)
            except UploadUnavailable as exc:
                widget_error = str(exc)
            except Exception as exc:
                widget_error = f"ipywidgets uploader unavailable: {exc}"

        try:
            selected = _tk_pick_files()
        except UploadUnavailable as exc:
            _SECRET_UPLOAD_STATE["last_error"] = str(exc)
            message = str(exc)
            if widget_error:
                message += f" Widget uploader also unavailable: {widget_error}"
            raise UploadUnavailable(
                message + " Use load_data('path/to/file.csv') for direct path loading."
            ) from exc
        if not selected:
            print("No file selected. The registry was not changed.")
            return {}
        return load_data(selected, names=names, replace=replace, activate=False, preview=preview)


    def upload_one(**kwargs):
        """Select one file and return its DataFrame, or None when cancelled."""
        loaded = upload_data(**kwargs)
        if not isinstance(loaded, dict) or not loaded:
            return None
        return next(iter(loaded.values()))


    # ---------------------------------------------------------------------------
    # Reporting and export helpers used by the existing question cells
    # ---------------------------------------------------------------------------

    def _export_path(path, default_name):
        target = Path(path) if path is not None else Path(EXPORT_DIR) / default_name
        target = target.expanduser().resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        return target


    def export_results(path=None, *, results=None):
        """Write the recorded results as strict JSON; create the directory first."""
        target = _export_path(path, "stat8100_results.json")
        payload = jsonable(RESULTS if results is None else results)
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True,
                       allow_nan=False) + "\n",
            encoding="utf-8",
        )
        print(f"Results exported to {target}")
        return target


    def q4_table_actions(table=None, name="q4_table", path=None):
        """Q4-compatible table display/export helper."""
        if table is None:
            raise ValueError("q4_table_actions() needs a DataFrame.")
        if not isinstance(table, pd.DataFrame):
            table = pd.DataFrame(table)
        if path is not None:
            target = _export_path(path, f"{name}.csv")
            table.to_csv(target, index=False)
            print(f"Table exported to {target}")
        return show_output(table, name)


    def _save_figure(fig, path, dpi=300):
        target = _export_path(path, "figure.png")
        fig.savefig(target, dpi=dpi, bbox_inches="tight")
        print(f"Figure exported to {target}")
        return target


    def q4_figure_actions(fig=None, name="q4_figure", path=None, dpi=300, close=False):
        """Q4-compatible figure display/export helper."""
        fig = fig if fig is not None else plt.gcf()
        if path is not None:
            _save_figure(fig, path, dpi=dpi)
        result = show_output(fig, name)
        if close:
            plt.close(fig)
        return result


    def q4_report_actions(report=None, name="q4_report", path=None):
        """Q4-compatible report display/export helper."""
        if report is None:
            report = ""
        if path is not None:
            target = _export_path(path, f"{name}.txt")
            target.write_text(str(report), encoding="utf-8")
            print(f"Report exported to {target}")
        return show_output(report, name)


    # ---------------------------------------------------------------------------
    # Bootstrap: consume supplied frames, optionally load MNH_DATA_DIR samples
    # ---------------------------------------------------------------------------

    for _uploaded_name, _uploaded_frame in list(_uploaded_frames.items()):
        if not isinstance(_uploaded_frame, pd.DataFrame):
            continue
        _dataset_key = _identify_dataset(_uploaded_name, _uploaded_frame.columns)
        if _dataset_key is None:
            _dataset_key = _identify_dataset("uploaded.csv", _uploaded_frame.columns)
        if _dataset_key is None:
            _dataset_key = _dataset_token(_uploaded_name)
        if _dataset_key in DATASETS:
            raise ValueError(
                f"More than one uploaded file matches the {_dataset_key} dataset. "
                "Upload only one file per dataset type."
            )
        DATASETS[_dataset_key] = prepare_frame(_dataset_key, _uploaded_frame)
        DATA_PATHS[_dataset_key] = Path(_uploaded_name)
        _remember_dataset(
            _dataset_key, DATASETS[_dataset_key],
            source=_uploaded_name, format="dataframe",
        )

    if not DATASETS and os.environ.get("MNH_DATA_DIR"):
        try:
            _bundled_paths = resolve_data_paths()
        except FileNotFoundError:
            _bundled_paths = {}
        for _key, _path in _bundled_paths.items():
            _frame = prepare_frame(_key, _read_csv_source(_path))
            DATASETS[_key] = _frame
            DATA_PATHS[_key] = _path
            _remember_dataset(_key, _frame, source=_path, format="csv")

    if _active_name is None and DATASETS:
        _active_name = next(iter(DATASETS))
    _sync_legacy_aliases()

    _UPLOAD_WIDGET = None
    _UPLOAD_STATUS = None
    if _IN_NOTEBOOK:
        try:
            import ipywidgets as widgets
            from IPython.display import display
            _UPLOAD_WIDGET = widgets.FileUpload(
                accept=".csv,.xlsx,.xls,.parquet", multiple=True,
                description="Choose datasets",
                style={"button_color": "#176b45"},
                layout=widgets.Layout(width="100%"),
            )
            _UPLOAD_STATUS = widgets.Output()
            _UPLOAD_WIDGET.observe(_show_dataset_upload, names="value")
            display(widgets.VBox([
                widgets.HTML(
                    "<h3 style='margin:0'>STAT 8100 · Initialise and upload datasets</h3>"
                    "<p style='margin:4px 0 8px'>Select one or more CSV, XLSX, XLS or "
                    "Parquet files. Datasets are validated and registered in this "
                    "notebook session. Then run any Q1–Q10 cell in any order.</p>"
                ),
                _UPLOAD_WIDGET, _UPLOAD_STATUS,
            ]))
        except ImportError:
            print("Browser upload requires ipywidgets enabled in this Jupyter environment. "
                  "Install with: pip install ipywidgets, or call load_data('path/to/file.csv').")
        except Exception as _widget_error:
            print("Browser upload unavailable:", _widget_error)

    _loaded_shapes = ", ".join(f"{key}={frame.shape}" for key, frame in DATASETS.items())
    print("Datasets registered from the shared uploader:", _loaded_shapes or "none")
    if not DATASETS:
        print("No uploaded datasets found. Run the shared CSV uploader, then rerun this setup cell.")
    else:
        print("Registered datasets:", ", ".join(sorted(DATASETS)))
        print("Explicit lookups are independent of the active dataset; "
              "use require_data('anc_cohort') or require_data('postpartum_survival').")
    show_progress()
''').strip() + "\n"

CODE["audit"] = dedent(r'''
    import hashlib

    audit_rows = []
    for key, frame in DATASETS.items():
        audit_rows.append({
            "dataset": DATA_FILES.get(
                key, DATASET_METADATA.get(key, {}).get("original_name", key)
            ),
            "rows": int(frame.shape[0]),
            "columns": int(frame.shape[1]),
            "sha256": hashlib.sha256(frame.to_csv(index=False, lineterminator=chr(10)).encode("utf-8")).hexdigest().upper(),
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

        # Compare the recorded flags with the source rule on complete pairs only.
        # A plain comparison turns a missing source value into False, which would
        # misreport every missing birthweight as a derived-variable mismatch.
        def _derived_check(source, cutoff, recorded):
            pair = anc[[source, recorded]].dropna()
            matches = (pair[source] < cutoff).astype(int) == pair[recorded].astype(int)
            return int((~matches).sum()), int(matches.size)

        anaemia_mismatches, anaemia_evaluable = _derived_check("hb", 11, "anaemia")
        preterm_mismatches, preterm_evaluable = _derived_check("gest_age", 37, "preterm")
        lowbw_mismatches, lowbw_evaluable = _derived_check("birthweight", 2500, "low_bw")
        print("\nDerived-variable checks (mismatches among evaluable rows):")
        print("  anaemia vs hb<11:", anaemia_mismatches,
              "evaluable:", anaemia_evaluable)
        print("  preterm vs gest_age<37:", preterm_mismatches,
              "evaluable:", preterm_evaluable)
        print("  low_bw vs birthweight<2500:", lowbw_mismatches,
              "evaluable:", lowbw_evaluable)
        audit_result.update({
            "education_levels": anc["education"].value_counts(dropna=False).to_dict(),
            "facility_levels": anc["facility_type"].value_counts(dropna=False).to_dict(),
            "iptp3_levels": anc["iptp3"].value_counts(dropna=False).to_dict(),
            "anaemia_mismatches": anaemia_mismatches,
            "preterm_mismatches": preterm_mismatches,
            "lowbw_mismatches": lowbw_mismatches,
        })

    for key, frame in DATASETS.items():
        print(f"{key.upper()} column order:", list(frame.columns))
    record("Audit", audit_result)
''').strip() + "\n"

CODE["q1a"] = dedent(r'''
    # Prerequisite: run the "Reusable setup" cell once in this kernel.
    if not all(name in globals() for name in ("DATASETS", "require_data", "record", "show_publication_table")):
        raise RuntimeError("Run the Reusable setup cell first. This question cell uses its registered datasets and output helpers.")
    
    anc_data = require_data("anc").copy()
    required = {"preterm", "low_bw"}
    missing_columns = required.difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"ANC dataset is missing required columns: {sorted(missing_columns)}")
    
    q1a_rows = []
    for column, label in (("preterm", "Preterm delivery"), ("low_bw", "Low birth weight")):
        values = pd.to_numeric(anc_data[column], errors="coerce").dropna()
        invalid = sorted(set(values.unique()) - {0, 1})
        if invalid:
            raise ValueError(f"{column} must contain only 0/1 values; found {invalid}.")
        if values.empty:
            raise ValueError(f"No non-missing observations are available for {column}.")
        q1a_rows.append({
            "event": label,
            "count": int(values.sum()),
            "denominator": int(values.size),
            "sample_proportion": float(values.mean()),
        })
    
    q1a_table = pd.DataFrame(q1a_rows)
    show_publication_table(
        q1a_table,
        caption="STAT 8100 Q1a: marginal probabilities",
        note="Each outcome uses its own non-missing denominator. These are sample proportions from the supplied teaching cohort.",
        name="q1a_table",
        index=False,
    )
    record("Q1a", q1a_table.to_dict(orient="records"))
    
''').strip() + "\n"

CODE["q1b"] = dedent(r'''
    anc_data = require_data("anc").copy()
    required_columns = ["preterm", "low_bw"]
    missing_columns = set(required_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"Q1b dataset is missing required columns: {sorted(missing_columns)}")

    complete = anc_data[required_columns].apply(pd.to_numeric, errors="coerce").dropna()
    for column in required_columns:
        invalid = ~complete[column].isin([0, 1])
        if invalid.any():
            raise ValueError(f"Q1b column {column!r} must contain only 0/1 after excluding missing values.")
        complete[column] = complete[column].astype(int)
    if complete.empty:
        raise ValueError("No complete preterm/low-birthweight pairs are available.")

    contingency_q1 = pd.crosstab(
        complete["preterm"].map({0: "Term", 1: "Preterm"}),
        complete["low_bw"].map({0: "Normal birthweight", 1: "Low birthweight"}),
        margins=True,
    )
    n_preterm = int((complete["preterm"] == 1).sum())
    n_term = int((complete["preterm"] == 0).sum())
    low_preterm = int(complete.loc[complete["preterm"] == 1, "low_bw"].sum())
    low_term = int(complete.loc[complete["preterm"] == 0, "low_bw"].sum())
    risk_preterm = low_preterm / n_preterm if n_preterm else None
    risk_term = low_term / n_term if n_term else None
    risk_difference = (risk_preterm - risk_term) if risk_preterm is not None and risk_term is not None else None
    risk_ratio = (risk_preterm / risk_term) if risk_preterm is not None and risk_term not in (None, 0) else None

    q1b_table = pd.DataFrame({
        "stratum": ["Preterm (preterm=1)", "Term (preterm=0)"],
        "low_bw_count": [low_preterm, low_term],
        "stratum_n": [n_preterm, n_term],
        "P(low_bw | stratum)": [risk_preterm, risk_term],
    })
    show_publication_table(
        q1b_table,
        caption="STAT 8100 Q1b: conditional probabilities",
        note="Conditional probabilities use complete pairs for preterm and low-birth-weight status.",
        name="q1b_table",
        index=False,
    )
    show_publication_table(
        contingency_q1,
        caption="STAT 8100 Q1b: 2 × 2 contingency table",
        note="Rows are term/preterm status; columns are normal/low birthweight.",
        name="contingency_q1",
        index=True,
    )
    print(f"Complete outcome pairs: {len(complete)} of {len(anc_data)}")
    print(f"Risk difference (preterm minus term): {risk_difference if risk_difference is not None else 'Not estimable'}")
    print(f"Risk ratio (preterm versus term): {risk_ratio if risk_ratio is not None else 'Not estimable'}")
    record("Q1b", {
        "table": q1b_table.to_dict(orient="records"),
        "contingency": contingency_q1.to_dict(),
        "risk_difference": risk_difference,
        "risk_ratio": risk_ratio,
    })
''').strip() + "\n"

CODE["q2b"] = dedent(r'''
    # Prerequisite: run the "Reusable setup" cell once in this kernel.
    if not all(name in globals() for name in ("DATASETS", "require_data", "record", "show_publication_table")):
        raise RuntimeError("Run the Reusable setup cell first. This question cell uses its registered datasets and output helpers.")
    
    anc_data = require_data("anc").copy()
    desc_columns = ["age", "bmi", "hb", "gest_age", "birthweight"]
    missing_columns = set(desc_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"ANC dataset is missing required descriptive columns: {sorted(missing_columns)}")
    
    rows = []
    for column in desc_columns:
        series = pd.to_numeric(anc_data[column], errors="coerce")
        valid = series.dropna()
        q1, q3 = valid.quantile([0.25, 0.75]) if not valid.empty else (np.nan, np.nan)
        rows.append({
            "variable": column,
            "n_non_missing": int(valid.size),
            "n_missing": int(series.isna().sum()),
            "mean": float(valid.mean()) if not valid.empty else None,
            "sd": float(valid.std(ddof=1)) if valid.size >= 2 else None,
            "median": float(valid.median()) if not valid.empty else None,
            "IQR": float(q3 - q1) if pd.notna(q1) and pd.notna(q3) else None,
        })
    
    q2b_summary = pd.DataFrame(rows)
    show_publication_table(
        q2b_summary,
        caption="STAT 8100 Q2b: descriptive statistics",
        note="Missing values are excluded separately for each variable; denominators are shown explicitly.",
        name="q2b_summary",
        index=False,
    )
    record("Q2b", q2b_summary.to_dict(orient="records"))
    
''').strip() + "\n"

CODE["q2c"] = dedent(r'''
    # Prerequisite: run the "Reusable setup" cell once in this kernel.
    if not all(name in globals() for name in ("DATASETS", "require_data", "record", "show_publication_table", "show_output")):
        raise RuntimeError("Run the Reusable setup cell first. This question cell uses its registered datasets and output helpers.")
    
    anc_data = require_data("anc").copy()
    dist_columns = ["birthweight", "gest_age"]
    missing_columns = set(dist_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"ANC dataset is missing required distribution columns: {sorted(missing_columns)}")
    
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    dist_rows = []
    for axis, column in zip(axes, dist_columns):
        values = pd.to_numeric(anc_data[column], errors="coerce").dropna()
        if values.empty:
            axis.text(0.5, 0.5, "No non-missing observations", ha="center", va="center", transform=axis.transAxes)
            axis.set_title(f"Distribution of {column}")
            continue
    
        sns.histplot(values, kde=bool(values.size >= 3 and values.nunique() > 1), bins=24, ax=axis)
        axis.axvline(values.mean(), linestyle="--", label="Mean")
        axis.axvline(values.median(), linestyle=":", label="Median")
        axis.set_title(f"Distribution of {column}")
        axis.legend(fontsize=8)
    
        q1, q3 = values.quantile([0.25, 0.75])
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        dist_rows.append({
            "variable": column,
            "n": int(values.size),
            "mean": float(values.mean()),
            "median": float(values.median()),
            "sd": float(values.std(ddof=1)) if values.size >= 2 else None,
            "skewness": float(values.skew()) if values.size >= 3 and values.nunique() > 1 else None,
            "iqr_outliers_low": int((values < low).sum()),
            "iqr_outliers_high": int((values > high).sum()),
        })
    
    plt.tight_layout()
    show_output(plt.gcf(), "q2c_distributions")
    plt.close("all")
    q2c_summary = pd.DataFrame(dist_rows)
    show_publication_table(
        q2c_summary,
        caption="STAT 8100 Q2c: distribution summaries",
        note="The histogram shows shape; the table reports centre, spread, missingness and the 1.5 × IQR outlier rule.",
        name="q2c_summary",
        index=False,
    )
    record("Q2c", q2c_summary.to_dict(orient="records"))
    
''').strip() + "\n"

CODE["q2d"] = dedent(r'''
    # Prerequisite: run the "Reusable setup" cell once in this kernel.
    if not all(name in globals() for name in ("DATASETS", "require_data", "record", "show_output")):
        raise RuntimeError("Run the Reusable setup cell first. This question cell uses its registered datasets and output helpers.")
    
    anc_data = require_data("anc").copy()
    required = {"gest_age", "birthweight"}
    missing_columns = required.difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"ANC dataset is missing correlation columns: {sorted(missing_columns)}")
    
    corr_data = anc_data[["gest_age", "birthweight"]].apply(pd.to_numeric, errors="coerce").dropna()
    if len(corr_data) < 4:
        raise ValueError(f"At least four complete gestational-age/birthweight pairs are required; found {len(corr_data)}.")
    if corr_data["gest_age"].nunique() < 2 or corr_data["birthweight"].nunique() < 2:
        raise ValueError("Pearson and Spearman correlations cannot be calculated because one variable is constant.")
    
    pearson = st.pearsonr(corr_data["gest_age"], corr_data["birthweight"])
    spearman = st.spearmanr(corr_data["gest_age"], corr_data["birthweight"])
    pearson_ci = pearson.confidence_interval(confidence_level=0.95)
    
    fig, ax = plt.subplots(figsize=(7, 4.8))
    sns.regplot(
        data=corr_data,
        x="gest_age",
        y="birthweight",
        scatter_kws={"alpha": 0.55, "s": 24},
        line_kws={"color": "#d97706"},
        ax=ax,
    )
    ax.set_title("Gestational age vs birthweight (simulated teaching data)")
    ax.set_xlabel("Gestational age (weeks)")
    ax.set_ylabel("Birthweight (g)")
    plt.tight_layout()
    show_output(fig, "q2d_correlation")
    plt.close(fig)
    
    print(f"Complete pairs: {len(corr_data)}")
    print(f"Pearson r = {pearson.statistic:.4f}, p = {pearson.pvalue:.4g}, 95% CI [{pearson_ci.low:.4f}, {pearson_ci.high:.4f}]")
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
    anc_data = require_data("anc").copy()
    required_columns = ["birthweight"]
    missing_columns = set(required_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"Q3A dataset is missing required columns: {sorted(missing_columns)}")
    
    
    bw = anc_data["birthweight"].dropna()
    n = int(bw.size)
    if n < 2:
        raise ValueError(f"At least two non-missing birthweight observations are required; found {n}.")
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
    anc_data = require_data("anc").copy()
    required_columns = ["anaemia"]
    missing_columns = set(required_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"Q3B dataset is missing required columns: {sorted(missing_columns)}")
    
    
    anaemia = anc_data["anaemia"].dropna().astype(int)
    events = int(anaemia.sum())
    denominator = int(anaemia.size)
    if denominator == 0:
        raise ValueError("No non-missing anaemia observations are available.")
    prevalence = events / denominator
    wilson_ci = proportion_confint(events, denominator, alpha=0.05, method="wilson")
    print(f"Anaemia events: {events}")
    print(f"Eligible non-missing denominator: {denominator}")
    print(f"Prevalence: {prevalence:.4f} ({prevalence * 100:.2f}%)")
    print(f"Wilson 95% CI: [{wilson_ci[0]:.4f}, {wilson_ci[1]:.4f}]")
    print(f"Records excluded from denominator: {int(anc_data['anaemia'].isna().sum())}")
    record("Q3b", {
        "events": events, "denominator": denominator,
        "prevalence": float(prevalence),
        "ci": [float(wilson_ci[0]), float(wilson_ci[1])],
        "missing_excluded": int(anc_data["anaemia"].isna().sum()),
    })
    
''').strip() + "\n"

CODE["q3d"] = dedent(r'''
    anc_data = require_data("anc").copy()
    required_columns = ["facility_type","birthweight"]
    missing_columns = set(required_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"Q3D dataset is missing required columns: {sorted(missing_columns)}")
    
    
    facility_order = ["Urban", "Peri-urban", "Rural"]
    facility_rows = []
    for facility in facility_order:
        values = anc_data.loc[anc_data["facility_type"] == facility, "birthweight"].dropna()
        n_f = int(values.size)
        if n_f < 2:
            raise ValueError(f"Facility {facility!r} has fewer than two non-missing birthweight observations.")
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
    anc_data = require_data("anc").copy()
    required_columns = ["iptp3","birthweight"]
    missing_columns = set(required_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"Q4 dataset is missing required columns: {sorted(missing_columns)}")
    
    
    yes = anc_data.loc[anc_data["iptp3"] == "Yes", "birthweight"].dropna()
    no = anc_data.loc[anc_data["iptp3"] == "No", "birthweight"].dropna()
    if yes.size < 2 or no.size < 2:
        raise ValueError(f"Both IPTp3 groups need at least two non-missing birthweight values; Yes={yes.size}, No={no.size}.")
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
    
    shapiro_yes = st.shapiro(yes) if 3 <= yes.size <= 5000 else None
    shapiro_no = st.shapiro(no) if 3 <= no.size <= 5000 else None
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    sns.boxplot(data=anc_data, x="iptp3", y="birthweight", order=["No", "Yes"], ax=axes[0, 0])
    axes[0, 0].set_title("Birthweight by IPTp3 status")
    sns.histplot(yes, kde=True, color="#166534", label="IPTp3 Yes", ax=axes[0, 1])
    sns.histplot(no, kde=True, color="#b45309", label="IPTp3 No", ax=axes[0, 1])
    axes[0, 1].set_title("Group distributions")
    axes[0, 1].legend()
    sm.qqplot(yes, line="45", fit=True, ax=axes[1, 0])
    axes[1, 0].set_title("Q-Q plot: IPTp3 Yes")
    sm.qqplot(no, line="45", fit=True, ax=axes[1, 1])
    axes[1, 1].set_title("Q-Q plot: IPTp3 No")
    plt.tight_layout()
    show_output(plt.gcf(), "q4_iptp3_comparison")
    plt.close("all")
    
    show_publication_table(group_summary, caption="STAT 8100 group summary", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="group_summary", index=False)
    print("Independence must be justified from the study design; it cannot be established by a test on these outcome values.")
    print(f"Shapiro-Wilk IPTp3 Yes: {('not calculated (n outside 3–5000)' if shapiro_yes is None else f'W={shapiro_yes.statistic:.4f}, p={shapiro_yes.pvalue:.4g}')}")
    print(f"Shapiro-Wilk IPTp3 No: {('not calculated (n outside 3–5000)' if shapiro_no is None else f'W={shapiro_no.statistic:.4f}, p={shapiro_no.pvalue:.4g}')}")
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
        "shapiro_yes_p": None if shapiro_yes is None else float(shapiro_yes.pvalue),
        "shapiro_no_p": None if shapiro_no is None else float(shapiro_no.pvalue),
        "welch_t": float(welch.statistic), "welch_df": float(welch.df),
        "welch_p": float(welch.pvalue), "mean_difference": float(mean_diff),
        "welch_ci": [float(welch_ci.low), float(welch_ci.high)],
        "mann_whitney_u": float(mann.statistic),
        "mann_whitney_p": float(mann.pvalue),
        "rank_biserial": float(rank_biserial),
    })
    
''').strip() + "\n"

CODE["q5"] = dedent(r'''
    bp_data = require_data("bp").copy()
    required_columns = ["id","sbp_booking","sbp_36wk"]
    missing_columns = set(required_columns).difference(bp_data.columns)
    if missing_columns:
        raise ValueError(f"Q5 dataset is missing required columns: {sorted(missing_columns)}")
    
    
    paired = bp_data[["id", "sbp_booking", "sbp_36wk"]].copy()
    paired[["sbp_booking", "sbp_36wk"]] = paired[["sbp_booking", "sbp_36wk"]].apply(pd.to_numeric, errors="coerce")
    paired = paired.dropna(subset=["sbp_booking", "sbp_36wk"]).copy()
    if len(paired) < 3:
        raise ValueError(f"At least three complete paired blood-pressure observations are required; found {len(paired)}.")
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
    anc_data = require_data("anc").copy()
    required_columns = ["facility_type","hb"]
    missing_columns = set(required_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"Q6 dataset is missing required columns: {sorted(missing_columns)}")
    
    
    facility_order = ["Urban", "Peri-urban", "Rural"]
    hb_groups = [anc_data.loc[anc_data["facility_type"] == f, "hb"].dropna()
                 for f in facility_order]
    if any(group.size < 2 for group in hb_groups):
        raise ValueError("Each facility group needs at least two non-missing haemoglobin observations for ANOVA.")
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
    anova_df_within = int(anc_data["hb"].notna().sum()) - len(hb_groups)
    tukey = pairwise_tukeyhsd(
        anc_data["hb"].dropna(),
        anc_data.loc[anc_data["hb"].notna(), "facility_type"],
        alpha=0.05,
    )
    tukey_data = tukey.summary().data
    tukey_df = pd.DataFrame(tukey_data[1:], columns=tukey_data[0])
    # Keep Tukey because the exercise explicitly requests it; add Games-Howell
    # as the unequal-variance pairwise sensitivity analysis.
    from itertools import combinations
    gh_rows = []
    k_groups = len(hb_groups)
    for i, j in combinations(range(k_groups), 2):
        g1, g2 = hb_groups[i], hb_groups[j]
        difference = float(g1.mean() - g2.mean())
        a = float(g1.var(ddof=1)) / len(g1)
        b = float(g2.var(ddof=1)) / len(g2)
        se2 = a + b
        df_gh = se2**2 / (a**2/(len(g1)-1) + b**2/(len(g2)-1))
        q_stat = abs(difference) / np.sqrt(se2/2)
        p_gh = float(st.studentized_range.sf(q_stat, k_groups, df_gh))
        q_crit = float(st.studentized_range.ppf(0.95, k_groups, df_gh))
        margin = q_crit * np.sqrt(se2/2)
        gh_rows.append({
            "group1": facility_order[i], "group2": facility_order[j],
            "mean_difference_group1_minus_group2": difference,
            "ci_low": difference-margin, "ci_high": difference+margin,
            "df": float(df_gh), "q": float(q_stat), "p_adjusted": p_gh,
            "reject_0.05": bool(p_gh < 0.05),
        })
    games_howell_df = pd.DataFrame(gh_rows)
    alex_govern = st.alexandergovern(*hb_groups)
    kruskal = st.kruskal(*hb_groups)
    
    temp = anc_data.loc[anc_data["hb"].notna(), ["facility_type", "hb"]].copy()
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
    show_publication_table(tukey_df, caption="STAT 8100 tukey df", note="Tukey HSD assumes equal variances; interpret cautiously because Levene's test is significant.", name="tukey_df", index=False)
    print("\nGames-Howell pairwise comparisons (unequal-variance adjustment):")
    show_publication_table(games_howell_df, caption="STAT 8100 Games-Howell", note="Welch-Satterthwaite degrees of freedom and studentized-range multiplicity adjustment; use this as the primary pairwise sensitivity analysis when variances differ.", name="games_howell_df", index=False)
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
        "games_howell": games_howell_df.to_dict(orient="records"),
        "alexander_govern_a": float(alex_govern.statistic),
        "alexander_govern_p": float(alex_govern.pvalue),
        "kruskal_h": float(kruskal.statistic), "kruskal_p": float(kruskal.pvalue),
    })
    
''').strip() + "\n"

CODE["q7a"] = dedent(r'''
    anc_data = require_data("anc").copy()
    required_columns = ["education","anaemia"]
    missing_columns = set(required_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"Q7A dataset is missing required columns: {sorted(missing_columns)}")
    
    
    edu_order = ["None", "Primary", "Secondary+"]
    edu = anc_data.dropna(subset=["education", "anaemia"]).copy()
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
    anc_data = require_data("anc").copy()
    required_columns = ["anaemia"]
    missing_columns = set(required_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"Q7B dataset is missing required columns: {sorted(missing_columns)}")
    
    
    anaemia_complete = anc_data["anaemia"].dropna().astype(int)
    x = int(anaemia_complete.sum())
    n = int(anaemia_complete.size)
    if n == 0:
        raise ValueError("No non-missing anaemia observations are available for the binomial test.")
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
    anc_data = require_data("anc").copy()
    required_columns = ["anaemia","preterm"]
    missing_columns = set(required_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"Q7C dataset is missing required columns: {sorted(missing_columns)}")
    
    
    sub = anc_data.dropna(subset=["anaemia", "preterm"]).copy()
    sub["anaemia"] = sub["anaemia"].astype(int)
    exposed = sub.loc[sub["anaemia"] == 1, "preterm"]
    unexposed = sub.loc[sub["anaemia"] == 0, "preterm"]
    if exposed.empty or unexposed.empty:
        raise ValueError("Both anaemia groups must contain complete preterm observations.")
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
    anc_data = require_data("anc").copy()
    required_columns = ["birthweight","gest_age"]
    missing_columns = set(required_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"Q8A dataset is missing required columns: {sorted(missing_columns)}")
    
    
    model_simple = smf.ols("birthweight ~ gest_age", data=anc_data).fit()
    simple_ci = model_simple.conf_int()
    simple_terms = pd.DataFrame({
        "term": model_simple.params.index,
        "coefficient": model_simple.params.values,
        "std_error": model_simple.bse.values,
        "ci_low": simple_ci.iloc[:, 0].values,
        "ci_high": simple_ci.iloc[:, 1].values,
        "p_value": model_simple.pvalues.values,
    })
    sns.regplot(data=anc_data, x="gest_age", y="birthweight",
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
    anc_data = require_data("anc").copy()
    required_columns = ["birthweight","gest_age","bmi","iptp3","anc_visits"]
    missing_columns = set(required_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"Q8B dataset is missing required columns: {sorted(missing_columns)}")
    
    
    anc_model = anc_data.dropna(subset=["bmi"]).copy()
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
    print("Records excluded for missing BMI:", int(anc_data["bmi"].isna().sum()))
    record("Q8b", {
        "terms": multi_terms.to_dict(orient="records"),
        "r_squared": float(model_multi.rsquared),
        "adj_r_squared": float(model_multi.rsquared_adj),
        "n": int(model_multi.nobs),
        "missing_bmi_excluded": int(anc_data["bmi"].isna().sum()),
    })
    
''').strip() + "\n"

CODE["q8c"] = dedent(r'''
    _required_cells = ('q8b',)
    _required_names = ('model_multi', 'anc_model')
    _missing = [name for name in _required_names if name not in globals()]
    if _missing:
        raise RuntimeError(
            "Run prerequisite code cell(s) " + ", ".join(_required_cells)
            + " before this cell. Missing objects: " + ", ".join(_missing)
        )
    
    # Prerequisite: run the "Reusable setup" cell once in this kernel.
    try:
        record
    except NameError as exc:
        raise RuntimeError(
            "Run the 'Reusable setup' cell before this cell. It creates "
            "the selected datasets, RESULTS and record(); this question cell reuses them."
        ) from exc
    
    anc_data = require_data("anc").copy()
    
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
    _required_cells = ('q8b',)
    _required_names = ('model_multi', 'anc_model', 'formula_base')
    _missing = [name for name in _required_names if name not in globals()]
    if _missing:
        raise RuntimeError(
            "Run prerequisite code cell(s) " + ", ".join(_required_cells)
            + " before this cell. Missing objects: " + ", ".join(_missing)
        )
    
    # Prerequisite: run the "Reusable setup" cell once in this kernel.
    try:
        record
    except NameError as exc:
        raise RuntimeError(
            "Run the 'Reusable setup' cell before this cell. It creates "
            "the selected datasets, RESULTS and record(); this question cell reuses them."
        ) from exc
    
    anc_data = require_data("anc").copy()
    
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
    _required_cells = ('q8b', 'q8d')
    _required_names = ('model_multi', 'model_extended')
    _missing = [name for name in _required_names if name not in globals()]
    if _missing:
        raise RuntimeError(
            "Run prerequisite code cell(s) " + ", ".join(_required_cells)
            + " before this cell. Missing objects: " + ", ".join(_missing)
        )
    
    # Prerequisite: run the "Reusable setup" cell once in this kernel.
    try:
        record
    except NameError as exc:
        raise RuntimeError(
            "Run the 'Reusable setup' cell before this cell. It creates "
            "the selected datasets, RESULTS and record(); this question cell reuses them."
        ) from exc
    
    anc_data = require_data("anc").copy()
    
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
    anc_data = require_data("anc").copy()
    required_columns = ["preterm","age","anaemia","anc_visits"]
    missing_columns = set(required_columns).difference(anc_data.columns)
    if missing_columns:
        raise ValueError(f"Q9 dataset is missing required columns: {sorted(missing_columns)}")
    
    
    logit_df = anc_data.dropna(subset=["anaemia"]).copy()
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
    
    mean_age = float(logit_df["age"].mean())
    visits_grid = np.arange(1, 11, dtype=float)
    curve = pd.DataFrame({
        "anc_visits": np.tile(visits_grid, 2),
        "anaemia": np.repeat([0, 1], visits_grid.size),
        "age": mean_age,
    })
    curve["predicted_probability"] = model_logit.predict(curve)
    sns.lineplot(data=curve, x="anc_visits", y="predicted_probability",
                 hue="anaemia", marker="o")
    plt.title(f"Model-based preterm probability by ANC visits and anaemia (age = mean {mean_age:.2f})")
    plt.ylabel("Predicted probability")
    plt.tight_layout()
    show_output(plt.gcf(), "q9_logistic_probability")
    plt.close("all")
    
    show_publication_table(logit_terms, caption="STAT 8100 logit terms", note="Descriptive or model-derived estimates; interpret alongside the accompanying methods, assumptions and missing-data rules.", name="logit_terms", index=False)
    print(f"Pseudo R-squared = {model_logit.prsquared:.4f}; n = {int(model_logit.nobs)}")
    print(f"Q9d prediction curve holds age constant at the analysis-sample mean: {mean_age:.2f} years.")
    for label, probability in zip(["No anaemia", "Anaemia"], scenario_probabilities):
        print(f"{label}: predicted probability = {probability:.4f}")
    record("Q9", {
        "terms": logit_terms.to_dict(orient="records"),
        "pseudo_r_squared": float(model_logit.prsquared),
        "n": int(model_logit.nobs),
        "prediction_curve_age_mean": mean_age,
        "scenario_probabilities": {
            "no_anaemia": float(scenario_probabilities.iloc[0]),
            "anaemia": float(scenario_probabilities.iloc[1]),
        },
    })
    
''').strip() + "\n"

CODE["q10a"] = dedent(r'''
    survival_data = require_data("survival").copy()
    required_columns = ["readmitted","time_days"]
    missing_columns = set(required_columns).difference(survival_data.columns)
    if missing_columns:
        raise ValueError(f"Q10A dataset is missing required columns: {sorted(missing_columns)}")
    
    
    n_surv = int(survival_data.shape[0])
    if n_surv == 0:
        raise ValueError("The postpartum survival dataset contains no observations.")
    events = int(survival_data["readmitted"].sum())
    censored = int(n_surv - events)
    censoring_proportion = censored / n_surv
    median_follow_up = float(survival_data["time_days"].median())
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
    survival_data = require_data("survival").copy()
    required_columns = ["readmitted","time_days"]
    missing_columns = set(required_columns).difference(survival_data.columns)
    if missing_columns:
        raise ValueError(f"Q10B dataset is missing required columns: {sorted(missing_columns)}")
    
    
    km_all = SurvfuncRight(survival_data["time_days"], survival_data["readmitted"])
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
    at_risk = [int((survival_data["time_days"] >= t).sum()) for t in risk_times]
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
    survival_data = require_data("survival").copy()
    required_columns = ["readmitted","time_days","anaemia"]
    missing_columns = set(required_columns).difference(survival_data.columns)
    if missing_columns:
        raise ValueError(f"Q10C dataset is missing required columns: {sorted(missing_columns)}")
    
    
    strata = ["Anaemia", "No anaemia"]
    if any(not (survival_data["anaemia"] == group).any() for group in strata):
        raise ValueError("Both anaemia strata must be represented for the Kaplan-Meier and log-rank comparison.")
    km_by_group = {
        group: SurvfuncRight(
            survival_data.loc[survival_data["anaemia"] == group, "time_days"],
            survival_data.loc[survival_data["anaemia"] == group, "readmitted"],
        )
        for group in strata
    }
    
    # Standard two-group log-rank test.
    event_times = np.sort(survival_data.loc[survival_data["readmitted"] == 1, "time_days"].unique())
    observed = expected = variance = 0.0
    for time_point in event_times:
        at_risk_all = int((survival_data["time_days"] >= time_point).sum())
        at_risk_a = int(((survival_data["time_days"] >= time_point) &
                         (survival_data["anaemia"] == "Anaemia")).sum())
        events_all = int(((survival_data["time_days"] == time_point) &
                          (survival_data["readmitted"] == 1)).sum())
        events_a = int(((survival_data["time_days"] == time_point) &
                        (survival_data["readmitted"] == 1) &
                        (survival_data["anaemia"] == "Anaemia")).sum())
        proportion = at_risk_a / at_risk_all
        observed += events_a
        expected += events_all * proportion
        if at_risk_all > 1:
            variance += (events_all * proportion * (1 - proportion) *
                         (at_risk_all - events_all) / (at_risk_all - 1))
    if variance <= 0:
        raise ValueError("The log-rank variance is zero; a two-group log-rank statistic is not estimable.")
    logrank_chi2 = (observed - expected) ** 2 / variance
    logrank_p = float(st.chi2.sf(logrank_chi2, df=1))
    
    fig, (ax, risk_ax) = plt.subplots(
        2, 1, figsize=(9, 6.5), sharex=True,
        gridspec_kw={"height_ratios": [3, 1]},
    )
    colors = {"Anaemia": "#b45309", "No anaemia": "#0b4f8a"}
    risk_times = [0, 90, 180, 270, 365]
    risk_rows = []
    for group in strata:
        km = km_by_group[group]
        ax.step(np.r_[0, km.surv_times], np.r_[1, km.surv_prob], where="post",
                label=group, color=colors[group])
        group_times = survival_data.loc[survival_data["anaemia"] == group, "time_days"]
        risk_rows.append([group] + [str(int((group_times >= t).sum())) for t in risk_times])
    ax.set(title="Kaplan-Meier curves by anaemia status",
           ylabel="Survival probability")
    ax.set_ylim(0, 1.02)
    ax.legend()
    risk_ax.set_axis_off()
    risk_table = risk_ax.table(
        cellText=[["Anaemia group / day"] + [str(t) for t in risk_times]] + risk_rows,
        cellLoc="center", loc="top",
    )
    risk_table.auto_set_font_size(False)
    risk_table.set_fontsize(9)
    risk_table.scale(1, 1.6)
    risk_ax.set_xlabel("Days post-partum")
    plt.tight_layout()
    show_output(plt.gcf(), "q10c_km_by_anaemia")
    plt.close("all")
    
    print(f"Log-rank chi-square(1) = {logrank_chi2:.4f}, p = {logrank_p:.4g}")
    for group in strata:
        km = km_by_group[group]
        idx90 = int(np.searchsorted(km.surv_times, 90, side="right")) - 1
        n_group = int((survival_data["anaemia"] == group).sum())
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
    survival_data = require_data("survival").copy()
    required_columns = ["readmitted","time_days"]
    missing_columns = set(required_columns).difference(survival_data.columns)
    if missing_columns:
        raise ValueError(f"Q10D dataset is missing required columns: {sorted(missing_columns)}")
    
    
    events = int(survival_data["readmitted"].sum())
    total_person_time = float(survival_data["time_days"].sum())
    if total_person_time <= 0:
        raise ValueError("Total observed person-time must be greater than zero.")
    rate = events / total_person_time
    rate_per_1000 = rate * 1000
    rate_ci = (
        float(st.chi2.ppf(0.025, 2 * events) / (2 * total_person_time)),
        float(st.chi2.ppf(0.975, 2 * events + 2) / (2 * total_person_time)),
    )
    exponential_s90 = float(np.exp(-rate * 90))
    exponential_s180 = float(np.exp(-rate * 180))
    km_exp = SurvfuncRight(survival_data["time_days"], survival_data["readmitted"])
    exp_grid = np.linspace(0, float(survival_data["time_days"].max()), 250)
    km_step_times = np.r_[0, km_exp.surv_times]
    km_step_probs = np.r_[1.0, km_exp.surv_prob]
    exp_at_km_times = np.exp(-rate * km_exp.surv_times)
    max_abs_gap = float(np.max(np.abs(km_exp.surv_prob - exp_at_km_times)))
    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.step(km_step_times, km_step_probs, where="post",
            label="Observed Kaplan-Meier", color="#0b4f8a")
    ax.plot(exp_grid, np.exp(-rate * exp_grid), linestyle="--",
            label="Exponential model exp(-rate × time)", color="#b45309")
    ax.set(title="Exponential assumption: Kaplan-Meier versus constant-hazard model",
           xlabel="Days post-partum", ylabel="Readmission-free survival")
    ax.set_ylim(0, 1.02)
    ax.legend()
    plt.tight_layout()
    show_output(plt.gcf(), "q10d_exponential_vs_km")
    plt.close("all")
    print(f"Maximum absolute KM–exponential difference at event times = {max_abs_gap:.4f}")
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
        "km_exponential_max_abs_gap": max_abs_gap,
    })
    
''').strip() + "\n"

CODE["q10e"] = dedent(r'''
    survival_data = require_data("survival").copy()
    required_columns = ["time_days","readmitted","anaemia","delivery_mode","age"]
    missing_columns = set(required_columns).difference(survival_data.columns)
    if missing_columns:
        raise ValueError(f"Q10E dataset is missing required columns: {sorted(missing_columns)}")
    
    
    cox_design = pd.DataFrame({
        "anaemia": (survival_data["anaemia"] == "Anaemia").astype(float),
        "caesarean": (survival_data["delivery_mode"] == "Caesarean").astype(float),
        "age": survival_data["age"].astype(float),
    })
    cox_model = PHReg(
        endog=survival_data["time_days"].to_numpy(dtype=float),
        exog=cox_design.to_numpy(dtype=float),
        status=survival_data["readmitted"].to_numpy(dtype=int),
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
    _required_cells = ('q10e',)
    _required_names = ('cox_model', 'cox_design')
    _missing = [name for name in _required_names if name not in globals()]
    if _missing:
        raise RuntimeError(
            "Run prerequisite code cell(s) " + ", ".join(_required_cells)
            + " before this cell. Missing objects: " + ", ".join(_missing)
        )
    
    # Prerequisite: run the "Reusable setup" cell once in this kernel.
    try:
        record
    except NameError as exc:
        raise RuntimeError(
            "Run the 'Reusable setup' cell before this cell. It creates "
            "the selected datasets, RESULTS and record(); this question cell reuses them."
        ) from exc
    
    survival_data = require_data("survival").copy()
    required_columns = ["time_days","readmitted","anaemia","delivery_mode","age"]
    missing_columns = set(required_columns).difference(survival_data.columns)
    if missing_columns:
        raise ValueError(f"Q10F dataset is missing required columns: {sorted(missing_columns)}")
    
    
    raw_schoenfeld = np.asarray(cox_model.schoenfeld_residuals, dtype=float)
    if raw_schoenfeld.shape != (len(survival_data), len(cox_design.columns)):
        raise ValueError(
            "Unexpected Schoenfeld residual dimensions: "
            f"{raw_schoenfeld.shape}; expected {(len(survival_data), len(cox_design.columns))}."
        )
    event_mask = survival_data["readmitted"].to_numpy(dtype=int) == 1
    event_times = survival_data.loc[event_mask, "time_days"].to_numpy(dtype=float)
    event_residuals = raw_schoenfeld[event_mask, :]
    finite_rows = np.isfinite(event_residuals).all(axis=1) & np.isfinite(event_times)
    event_times = event_times[finite_rows]
    event_residuals = event_residuals[finite_rows, :]
    if len(event_times) < 4 or (event_times <= 0).any():
        raise ValueError("At least four event-time Schoenfeld residuals with positive follow-up times are required.")

    # Grambsch–Therneau-style scaling and time-trend tests. The fitted
    # coefficient covariance matrix scales the Schoenfeld residual vectors.
    covariance = np.asarray(cox_model.cov_params(), dtype=float)
    scaled_values = event_residuals @ covariance * len(event_times)
    scaled = pd.DataFrame(scaled_values, columns=cox_design.columns)
    scaled["time_days"] = event_times
    km_transform_fit = SurvfuncRight(
        survival_data["time_days"], survival_data["readmitted"]
    )
    km_indices = np.searchsorted(
        km_transform_fit.surv_times, event_times, side="right"
    ) - 1
    time_transform = np.where(
        km_indices >= 0,
        1.0 - km_transform_fit.surv_prob[np.maximum(km_indices, 0)],
        0.0,
    )
    scaled["time_transform"] = time_transform

    ph_rows = []
    for term in cox_design.columns:
        trend = sm.OLS(
            scaled[term].to_numpy(),
            sm.add_constant(scaled["time_transform"].to_numpy()),
        ).fit()
        statistic = float(trend.tvalues[1] ** 2)
        p_value = float(st.chi2.sf(statistic, df=1))
        rho, spearman_p = st.spearmanr(scaled[term], scaled["time_transform"])
        ph_rows.append({
            "term": term,
            "scaled_residual_time_slope": float(trend.params[1]),
            "chi_square": statistic,
            "df": 1,
            "p_value": p_value,
            "spearman_rho_descriptive": float(rho),
            "spearman_p": float(spearman_p),
        })
    ph_tests = pd.DataFrame(ph_rows)
    # Holm-adjust the primary linear trend tests and the supplementary
    # monotonic-rank screens together (six tests for three predictors).
    n_predictors = len(ph_tests)
    all_p = np.r_[ph_tests["p_value"].to_numpy(),
                  ph_tests["spearman_p"].to_numpy()]
    reject_all, p_holm_all, _, _ = multipletests(all_p, method="holm")
    ph_tests["p_linear_holm"] = p_holm_all[:n_predictors]
    ph_tests["p_spearman_holm"] = p_holm_all[n_predictors:]
    ph_tests["p_holm"] = np.minimum(
        ph_tests["p_linear_holm"], ph_tests["p_spearman_holm"]
    )
    ph_tests["flag_ph_concern"] = (
        reject_all[:n_predictors] | reject_all[n_predictors:]
    )
    # Joint multivariate Wald test for a common time trend across all
    # covariates. This preserves covariance between predictor-specific slopes.
    trend_design = sm.add_constant(scaled["time_transform"].to_numpy())
    trend_beta = np.linalg.lstsq(trend_design, scaled_values, rcond=None)[0]
    trend_residuals = scaled_values - trend_design @ trend_beta
    residual_covariance = (
        trend_residuals.T @ trend_residuals
        / (len(trend_design) - trend_design.shape[1])
    )
    slope_variance_factor = float(np.linalg.inv(trend_design.T @ trend_design)[1, 1])
    slope_covariance = residual_covariance * slope_variance_factor
    global_slope = trend_beta[1, :]
    global_stat = float(
        global_slope @ np.linalg.pinv(slope_covariance) @ global_slope
    )
    global_df = int(len(cox_design.columns))
    global_p = float(st.chi2.sf(global_stat, global_df))

    fig, axes = plt.subplots(1, len(cox_design.columns), figsize=(13, 4))
    for axis, term in zip(np.atleast_1d(axes), cox_design.columns):
        axis.scatter(scaled["time_transform"], scaled[term], alpha=0.55, s=18)
        smooth = sm.nonparametric.lowess(
            scaled[term].to_numpy(), scaled["time_transform"].to_numpy(),
            frac=0.65, return_sorted=True,
        )
        axis.plot(smooth[:, 0], smooth[:, 1], color="#dc2626", linewidth=2)
        axis.axhline(0, color="#64748b", linestyle="--", linewidth=1)
        axis.set(title=f"Scaled Schoenfeld: {term}",
                 xlabel="KM-transformed event time", ylabel="Scaled residual")
    plt.tight_layout()
    show_output(plt.gcf(), "q10f_scaled_schoenfeld")
    plt.close("all")

    show_publication_table(
        ph_tests, caption="STAT 8100 scaled Schoenfeld PH tests",
        note="Each 1-df trend test assesses whether scaled Schoenfeld residuals vary systematically with KM-transformed event time; Holm adjustment controls the family-wise error across predictors.",
        name="ph_tests", index=False,
    )
    print("Formal Python diagnostic: 1-df time-trend tests of scaled Schoenfeld residuals (KM-transformed event time); this is a Grambsch–Therneau-style analogue, not an exact implementation of R survival::cox.zph().")
    print(f"Global PH trend test: chi-square({global_df}) = {global_stat:.3f}, p = {global_p:.4g}")
    for row in ph_tests.itertuples(index=False):
        print(f"{row.term}: Holm-adjusted p = {row.p_holm:.4g}; "
              f"{'potential PH violation' if row.flag_ph_concern else 'no detected time trend'}")
    record("Q10f", {
        "predictor_tests": ph_tests.to_dict(orient="records"),
        "global_chi_square": global_stat, "global_df": global_df,
        "global_p": global_p, "residual_type": "scaled Schoenfeld",
        "time_transform": "km",
    })
    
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


for _key in list(CODE):
    if _key == "setup":
        continue
    # Rebuild the guard prefix instead of blindly prepending it: cells copied
    # back from a generated artefact already contain the guards, and a second
    # prepend would run (and display) the same prerequisite check twice.
    _body = CODE[_key]
    _prefix = ""
    if _key in CELL_PREREQUISITE_NAMES:
        _cells, _names = CELL_PREREQUISITE_NAMES[_key]
        _prefix = _prerequisite_guard(_cells, _names)
        while _prefix and _body.startswith(_prefix):
            _body = _body[len(_prefix):]
    while _body.startswith(SETUP_GUARD):
        _body = _body[len(SETUP_GUARD):]
    CODE[_key] = _prefix + SETUP_GUARD + _body

# Which code cells appear inside each navigation card.
QUESTION_CODE = {
    "Q1a": ["q1a"], "Q1b": ["q1b"],
    "Q2a": [], "Q2b": ["q2b"], "Q2c": ["q2c"], "Q2d": ["q2d"],
    "Q3a": ["q3a"], "Q3b": ["q3b"], "Q3c": [], "Q3d": ["q3d"],
    "Q4a": [], "Q4b": ["q4"], "Q4c": ["q4"], "Q4d": ["q4"],
    "Q5a": [], "Q5b": ["q5"], "Q5c": ["q5"], "Q5d": ["q5"],
    "Q6a": ["q6"], "Q6b": ["q6"], "Q6c": ["q6"], "Q6d": ["q6"], "Q6e": [],
    "Q7a": ["q7a"], "Q7b": ["q7a"], "Q7c": ["q7b"], "Q7d": ["q7c"],
    "Q8a": ["q8a"], "Q8b": ["q8b"], "Q8c": ["q8c"],
    "Q8d": ["q8d"], "Q8e": ["q8e"],
    "Q9a": ["q9"], "Q9b": [], "Q9c": ["q9"], "Q9d": ["q9"],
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
