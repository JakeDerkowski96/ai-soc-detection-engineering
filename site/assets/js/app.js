/* Detection lab dashboard.
 * Renders four tabs from JSON files under data/. All text is inserted with
 * textContent, never innerHTML: Jira-derived strings are untrusted input. */
(function () {
  "use strict";

  var STATUS_LABEL = {
    done: "done", scaffolded: "scaffolded", in_progress: "in progress", todo: "to do", blocked: "blocked"
  };
  var CATEGORY_LABEL = { todo: "To do", in_progress: "In progress", done: "Done" };

  function h(tag, attrs, children) {
    var el = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "class") el.className = attrs[k];
      else if (k === "text") el.textContent = attrs[k];
      else el.setAttribute(k, attrs[k]);
    });
    (children || []).forEach(function (c) {
      if (c == null) return;
      el.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
    });
    return el;
  }
  function chip(text, cls, status) {
    var el = h("span", { class: "chip " + (cls || "plain"), text: text });
    if (status) el.classList.add("s-" + status);
    return el;
  }
  function safeHref(url) { return /^https:\/\//i.test(url || "") ? url : null; }
  function ago(iso) {
    var t = Date.parse(iso);
    if (isNaN(t)) return "";
    var d = Math.max(0, Math.floor((Date.now() - t) / 86400000));
    return d === 0 ? "today" : d + (d === 1 ? " day ago" : " days ago");
  }
  function fetchJson(name) {
    return fetch("data/" + name).then(function (r) {
      if (!r.ok) throw new Error(name + ": HTTP " + r.status);
      return r.json();
    });
  }
  function empty(text) { return h("p", { class: "empty", text: text }); }
  function sum(obj) { return Object.keys(obj || {}).reduce(function (a, k) { return a + obj[k]; }, 0); }

  /* ---------- Tab 1: build and metrics ---------- */
  function segments(counts, order, tag) {
    var wrap = h(tag || "dd", { class: "bar" });
    order.forEach(function (k) {
      var n = counts[k] || 0;
      for (var i = 0; i < n; i++) {
        var s = h("span", { class: "seg s-" + k, title: n + " " + (STATUS_LABEL[k] || k) });
        wrap.appendChild(s);
      }
    });
    return wrap;
  }
  function ledgerRow(label, value, detail) {
    return [h("dt", { text: label }), h("dd", { class: "num", text: String(value) }), h("dd", { class: "detail", text: detail || "" })];
  }
  function breakdown(counts) {
    var parts = Object.keys(counts || {}).map(function (k) { return counts[k] + " " + k; });
    return parts.length ? parts.join(", ") : "";
  }
  function ledger(rows) {
    var dl = h("dl", { class: "ledger" });
    rows.forEach(function (r) { r.forEach(function (n) { dl.appendChild(n); }); });
    return dl;
  }
  function renderOverview(panel, metrics, progress) {
    var frag = document.createDocumentFragment();

    frag.appendChild(h("div", {}, [
      h("h2", { text: "Validation pipeline" }),
      (function () {
        var ol = h("ol", { class: "pipeline" });
        progress.pipeline.forEach(function (st) {
          ol.appendChild(h("li", { class: "s-" + st.status }, [
            h("span", { class: "stage", text: st.stage }),
            h("span", { class: "detail", text: st.detail }),
            h("span", { class: "word", text: STATUS_LABEL[st.status] || st.status })
          ]));
        });
        return ol;
      })(),
      (function () {
        var legend = h("p", { class: "legendline" });
        Object.keys(progress.legend).forEach(function (k) {
          var s = h("span", { class: "s-" + k, text: STATUS_LABEL[k] + ": " + progress.legend[k] });
          legend.appendChild(s);
        });
        return legend;
      })()
    ]));

    var det = metrics.detections, scn = metrics.scenarios, val = metrics.validation;
    var hq = metrics.new_detection_queue, tq = metrics.tuning_queue, kb = metrics.knowledge_base;
    frag.appendChild(h("div", {}, [
      h("h2", { text: "Where things stand" }),
      ledger([
        ledgerRow("Detections", det.total, breakdown(det.by_status)),
        ledgerRow("Golden scenarios", scn.golden, "Human-authored; the DV agent cannot edit these"),
        ledgerRow("Generated scenarios", scn.generated, "Authored by the DV agent"),
        ledgerRow("Validation reports", val.reports, breakdown(val.latest_by_detection) && "Latest per detection: " + breakdown(val.latest_by_detection)),
        ledgerRow("New-detection queue", hq.total, breakdown(hq.by_priority)),
        ledgerRow("Open tuning items", tq.open, tq.source === "sample" ? "Sample data until Jira sync is configured" : "From Jira"),
        ledgerRow("Knowledge base notes", kb.notes, breakdown(kb.by_status)),
        ledgerRow("Schema contracts", metrics.schemas, "The interface between agents, lab and dashboard")
      ])
    ]));

    var phases = h("div", {}, [h("h2", { text: "Build progress" })]);
    var order = ["done", "scaffolded", "in_progress", "blocked", "todo"];
    progress.phases.forEach(function (ph) {
      var counts = {};
      ph.items.forEach(function (it) { counts[it.status] = (counts[it.status] || 0) + 1; });
      var done = counts.done || 0;
      var list = h("ul");
      ph.items.forEach(function (it) {
        list.appendChild(h("li", {}, [
          chip(STATUS_LABEL[it.status] || it.status, "", it.status),
          h("span", { text: it.title }),
          h("span", { class: "note", text: it.note })
        ]));
      });
      phases.appendChild(h("div", { class: "phase" }, [
        h("header", {}, [h("h3", { text: ph.name }), h("span", { class: "tally", text: done + " of " + ph.items.length + " done" })]),
        segments(counts, order, "div"),
        list
      ]));
    });
    frag.appendChild(phases);
    panel.replaceChildren(frag);
  }

  /* ---------- Tab 2: tuning queue ---------- */
  function renderTuning(panel, data) {
    var frag = document.createDocumentFragment();
    if (data.source === "sample") {
      frag.appendChild(h("p", { class: "banner", text:
        "Sample data. Live Jira sync is not configured yet, so these items are illustrative." }));
    }
    var items = data.items || [];
    var detections = Array.from(new Set(items.map(function (i) { return i.detection_id; }).filter(Boolean))).sort();
    var select = h("select", { id: "f-det" }, [h("option", { value: "", text: "All detections" })]);
    detections.forEach(function (d) { select.appendChild(h("option", { value: d, text: d })); });
    frag.appendChild(h("div", { class: "filters" }, [h("label", {}, ["Detection ", select])]));

    var board = h("div", { class: "board" });
    frag.appendChild(board);

    function draw() {
      var want = select.value;
      board.replaceChildren();
      ["todo", "in_progress", "done"].forEach(function (cat) {
        var col = items.filter(function (i) { return i.status_category === cat && (!want || i.detection_id === want); });
        var list = h("ul", { class: "work" });
        col.forEach(function (it) {
          var href = safeHref(it.url);
          var key = href ? h("a", { href: href, rel: "noopener noreferrer", text: it.key }) : h("span", { text: it.key });
          var meta = h("div", { class: "meta" });
          if (it.detection_id) meta.appendChild(chip(it.detection_id, "mono plain"));
          meta.appendChild(chip(it.priority, "plain"));
          (it.tenants || []).forEach(function (t) { meta.appendChild(chip(t, "mono plain")); });
          if (it.assignee) meta.appendChild(chip(it.assignee, "plain"));
          list.appendChild(h("li", { class: "p-" + String(it.priority).toLowerCase() }, [
            h("div", { class: "top" }, [key, h("span", { text: it.status + (it.updated ? " · " + ago(it.updated) : "") })]),
            h("p", { class: "title", text: it.summary }),
            meta
          ]));
        });
        board.appendChild(h("div", {}, [
          h("h3", {}, [CATEGORY_LABEL[cat], h("span", { text: String(col.length) })]),
          col.length ? list : empty("Nothing here.")
        ]));
      });
    }
    select.addEventListener("change", draw);
    draw();
    panel.replaceChildren(frag);
  }

  /* ---------- Tab 3: new detections ---------- */
  function renderNew(panel, data) {
    var items = data.items || [];
    var frag = document.createDocumentFragment();
    var pSel = h("select", { id: "f-pri" }, [h("option", { value: "", text: "Any priority" })]);
    ["high", "medium", "low"].forEach(function (p) { pSel.appendChild(h("option", { value: p, text: p })); });
    var sSel = h("select", { id: "f-stat" }, [h("option", { value: "", text: "Any status" })]);
    ["new", "triaged", "in-progress", "done", "rejected"].forEach(function (s) { sSel.appendChild(h("option", { value: s, text: s })); });
    frag.appendChild(h("div", { class: "filters" }, [h("label", {}, ["Priority ", pSel]), h("label", {}, ["Status ", sSel])]));
    var list = h("div", { class: "hunts" });
    frag.appendChild(list);

    function entry(it) {
      var q = h("pre", {}, [h("code", { text: it.suggested_query })]);
      var btn = h("button", { class: "copy", type: "button", text: "Copy query" });
      btn.addEventListener("click", function () {
        navigator.clipboard.writeText(it.suggested_query).then(function () {
          btn.textContent = "Copied";
          setTimeout(function () { btn.textContent = "Copy query"; }, 1500);
        }, function () { btn.textContent = "Copy failed"; });
      });
      var events = h("table", {}, [
        h("thead", {}, [h("tr", {}, [h("th", { text: "Table" }), h("th", { text: "What we need" }), h("th", { text: "Key fields" })])]),
        h("tbody", {}, (it.targeted_events || []).map(function (e) {
          return h("tr", {}, [h("td", { class: "mono", text: e.table }), h("td", { text: e.description }), h("td", { class: "mono", text: (e.key_fields || []).join(", ") })]);
        }))
      ]);
      var cons = h("ul", { class: "plain" }, (it.considerations || []).map(function (c) { return h("li", { text: c }); }));
      var tech = (it.mitre && it.mitre.techniques || []).map(function (t) { return chip(t, "mono plain"); });
      return h("details", {}, [
        h("summary", {}, [
          h("span", { class: "mono", text: it.id }),
          h("span", { text: it.title }),
          h("span", { class: "meta" }, [chip(it.priority, "plain"), chip(it.status, "plain")])
        ]),
        h("div", { class: "body" }, [
          h("div", {}, [h("h4", { text: "Description" }), h("p", { text: it.description })]),
          h("div", {}, [h("h4", { text: "Hypothesis" }), h("p", { text: it.hypothesis })]),
          h("div", {}, [h("h4", { text: "ATT&CK" }), h("div", { class: "meta" }, (it.mitre.tactics || []).map(function (t) { return chip(t, "plain"); }).concat(tech))]),
          h("div", {}, [h("h4", { text: "Targeted events" }), events]),
          h("div", {}, [h("h4", { text: "Suggested query" }), h("div", { class: "querywrap" }, [q, btn])]),
          h("div", {}, [h("h4", { text: "Considerations" }), cons])
        ])
      ]);
    }
    function draw() {
      var rows = items.filter(function (i) {
        return (!pSel.value || i.priority === pSel.value) && (!sSel.value || i.status === sSel.value);
      });
      list.replaceChildren.apply(list, rows.length ? rows.map(entry) : [empty("No hunting payloads match these filters.")]);
    }
    pSel.addEventListener("change", draw);
    sSel.addEventListener("change", draw);
    draw();
    panel.replaceChildren(frag);
  }

  /* ---------- Tab 4: validation runs ---------- */
  function renderValidation(panel, data) {
    var frag = document.createDocumentFragment();
    var dets = data.detections || [];
    frag.appendChild(h("div", {}, [
      h("h2", { text: "Detections" }),
      dets.length ? h("div", { class: "table-scroll" }, [h("table", {}, [
        h("thead", {}, [h("tr", {}, ["ID", "Name", "Status", "Severity", "Tier", "Techniques"].map(function (t) { return h("th", { text: t }); }))]),
        h("tbody", {}, dets.map(function (d) {
          return h("tr", {}, [h("td", { class: "mono", text: d.id }), h("td", { text: d.name }), h("td", { text: d.status }),
            h("td", { text: d.severity }), h("td", { text: d.tier }), h("td", { class: "mono", text: (d.techniques || []).join(", ") })]);
        }))
      ])]) : empty("No detections yet.")
    ]));
    var reps = data.reports || [];
    frag.appendChild(h("div", {}, [
      h("h2", { text: "Validation reports" }),
      reps.length ? h("div", { class: "table-scroll" }, [h("table", {}, [
        h("thead", {}, [h("tr", {}, ["When", "Detection", "Verdict", "Assurance", "Positive / negative", "Golden / generated", "Summary"].map(function (t) { return h("th", { text: t }); }))]),
        h("tbody", {}, reps.map(function (r) {
          var c = r.coverage;
          return h("tr", {}, [
            h("td", { class: "mono", text: (r.generated_at || "").slice(0, 16).replace("T", " ") }),
            h("td", { class: "mono", text: r.detection_id + " v" + r.detection_version }),
            h("td", {}, [chip(r.verdict, "verdict-" + r.verdict)]),
            h("td", { text: r.assurance }),
            h("td", { class: "mono", text: c.positive_cases + " / " + c.negative_cases }),
            h("td", { class: "mono", text: c.golden_cases + " / " + c.generated_cases }),
            h("td", { text: r.summary })
          ]);
        }))
      ])]) : empty("No validation reports yet. The first one appears after the first live run of the lab gate.")
    ]));
    panel.replaceChildren(frag);
  }

  /* ---------- Tabs ---------- */
  var tabs = Array.prototype.slice.call(document.querySelectorAll('[role="tab"]'));
  function select(name, focus) {
    tabs.forEach(function (t) {
      var on = t.dataset.tab === name;
      t.setAttribute("aria-selected", String(on));
      t.tabIndex = on ? 0 : -1;
      document.getElementById("panel-" + t.dataset.tab).hidden = !on;
      if (on && focus) t.focus();
    });
    if (location.hash !== "#" + name) history.replaceState(null, "", "#" + name);
  }
  tabs.forEach(function (t, i) {
    t.addEventListener("click", function () { select(t.dataset.tab); });
    t.addEventListener("keydown", function (e) {
      var next = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key];
      if (next === undefined) return;
      e.preventDefault();
      select(tabs[(next + tabs.length) % tabs.length].dataset.tab, true);
    });
  });

  function showError(id, err) {
    document.getElementById("panel-" + id).replaceChildren(h("p", { class: "banner", text: "Could not load this tab: " + err.message }));
  }

  Promise.all([fetchJson("metrics.json"), fetchJson("build-progress.json")])
    .then(function (r) {
      renderOverview(document.getElementById("panel-overview"), r[0], r[1]);
      document.getElementById("stamp").textContent = "Data built " + r[0].generated_at.replace("T", " ").replace("Z", " UTC");
    }).catch(function (e) { showError("overview", e); });
  fetchJson("tuning-queue.json").then(function (d) { renderTuning(document.getElementById("panel-tuning"), d); }).catch(function (e) { showError("tuning", e); });
  fetchJson("new-detections.json").then(function (d) { renderNew(document.getElementById("panel-new"), d); }).catch(function (e) { showError("new", e); });
  fetchJson("validation-runs.json").then(function (d) { renderValidation(document.getElementById("panel-validation"), d); }).catch(function (e) { showError("validation", e); });

  var start = location.hash.replace("#", "");
  select(tabs.some(function (t) { return t.dataset.tab === start; }) ? start : "overview");
})();
