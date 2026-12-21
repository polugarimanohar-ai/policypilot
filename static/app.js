(() => {
  "use strict";

  const SUGGESTIONS = [
    { doc: "Leave policy", q: "How many days of annual leave do I get?" },
    { doc: "Remote work", q: "Can I work from another country?" },
    { doc: "Expenses", q: "How soon must I file an expense report?" },
    { doc: "IT security", q: "How long does my password need to be?" },
  ];

  const STOP = new Set(("the and for are was were that this with from you your have has not can will but all any " +
    "per each into than then them they their its our out use used may must within").split(" "));

  const ICONS = {
    check: "M4 10.5l4 4 8-9",
    alert: "M10 4.5v6.5M10 14.5v.5",
    copy: "M7 7V4h9v9h-3M4 7h9v9H4z",
  };

  const $ = (sel, root = document) => root.querySelector(sel);

  function h(tag, attrs = {}, ...kids) {
    const el = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs)) {
      if (value == null || value === false) continue;
      if (key === "class") el.className = value;
      else if (key === "text") el.textContent = value;
      else if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
      else el.setAttribute(key, value === true ? "" : value);
    }
    for (const kid of kids.flat()) if (kid != null) el.append(kid);
    return el;
  }

  function icon(name) {
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 20 20");
    svg.setAttribute("class", "icon");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS(NS, "path");
    path.setAttribute("d", ICONS[name]);
    svg.append(path);
    return svg;
  }

  const els = {
    stream: $("#stream"),
    empty: $("#empty"),
    index: $("#index"),
    form: $("#composer"),
    q: $("#q"),
    send: $("#send"),
    count: $("#count"),
    status: $("#status"),
    reset: $("#reset"),
    pane: $("#evidence"),
    evidence: $("#evidence-body"),
    close: $("#close-evidence"),
  };

  const state = { turns: [], selectedId: null, busy: false, nextId: 1 };
  const reducedMotion = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- Answer text with clickable citations ---------- */

  function citedIds(turn) {
    const found = new Set([...turn.answer.matchAll(/\[(\d+)\]/g)].map((m) => Number(m[1])));
    const valid = turn.sources.filter((s) => found.has(s.id)).map((s) => s.id);
    return new Set(valid.length ? valid : turn.sources.map((s) => s.id));
  }

  function renderAnswer(turn) {
    const box = h("div", { class: "answer" });
    for (const para of turn.answer.split(/\n{2,}/)) {
      const p = h("p");
      for (const part of para.split(/(\[\d+\])/)) {
        const m = part.match(/^\[(\d+)\]$/);
        if (m && turn.sources.some((s) => s.id === Number(m[1]))) {
          const id = Number(m[1]);
          p.append(h("button", {
            type: "button", class: "cite", "aria-label": `Show source ${id}`, text: String(id),
            onclick: () => { selectTurn(turn.id, { open: true }); focusSource(turn.id, id); },
          }));
        } else if (part) {
          p.append(part);
        }
      }
      box.append(p);
    }
    return box;
  }

  /* ---------- Conversation ---------- */

  function entryFor(turn) {
    let el = document.getElementById(`t-${turn.id}`);
    if (!el) {
      el = h("article", { class: "entry", id: `t-${turn.id}` });
      els.stream.append(el);
    }
    return el;
  }

  function renderEntry(turn) {
    const el = entryFor(turn);
    el.classList.toggle("is-selected", state.selectedId === turn.id);
    const parts = [h("h2", { text: turn.question })];

    if (turn.status === "loading") {
      parts.push(h("p", { class: "working" }, "Searching your documents",
        h("span", { class: "dots", "aria-hidden": "true" }, h("span"), h("span"), h("span"))));
    } else if (turn.status === "error") {
      parts.push(h("div", { class: "error", role: "alert" }, turn.error + " ",
        h("button", { type: "button", class: "link", text: "Try again", onclick: () => retry(turn) })));
    } else {
      const cited = turn.grounded ? citedIds(turn) : new Set();
      parts.push(renderAnswer(turn));
      const verdict = turn.grounded
        ? h("span", { class: "verdict" }, icon("check"), `Answered from ${cited.size} ${cited.size === 1 ? "source" : "sources"}`)
        : h("span", { class: "verdict none" }, icon("alert"), "Not found in the documents");
      const copyBtn = h("button", { type: "button", class: "link", onclick: () => copyAnswer(turn, copyBtn) }, icon("copy"), "Copy");
      parts.push(h("div", { class: "entry-foot" }, verdict,
        h("button", { type: "button", class: "link", text: "See evidence", onclick: () => selectTurn(turn.id, { open: true }) }),
        copyBtn));
    }
    el.replaceChildren(...parts);
  }

  async function copyAnswer(turn, btn) {
    try {
      await navigator.clipboard.writeText(turn.answer);
      btn.lastChild.textContent = "Copied";
      setTimeout(() => { btn.lastChild.textContent = "Copy"; }, 1600);
    } catch { /* clipboard unavailable: ignore */ }
  }

  /* ---------- Evidence pane ---------- */

  const STEP_LABELS = {
    retrieve: "Searched the documents",
    grade: "Checked the passages",
    rewrite: "Rewrote the search",
    generate: "Wrote the answer",
    abstain: "Stopped without answering",
  };

  function parseStep(raw) {
    const m = raw.match(/^(retrieve|grade|rewrite|generate|abstain)(?: #(\d+))?:\s*(.*)$/);
    if (!m) return { title: raw, detail: "", tone: "" };
    const [, kind, n, rest] = m;
    let detail = rest, tone = "";
    if (kind === "retrieve") {
      const r = rest.match(/^'(.*)' -> (\d+) chunks?$/);
      detail = r ? `“${r[1]}” returned ${r[2]} passages` : rest;
    } else if (kind === "grade") {
      const ok = /sufficient/.test(rest) && !/insufficient/.test(rest);
      detail = ok ? "They contain enough to answer" : "They do not contain enough to answer";
      tone = ok ? "good" : "warn";
    } else if (kind === "rewrite") {
      detail = `New search: ${rest.replace(/^'|'$/g, "")}`;
    } else if (kind === "generate") {
      detail = "Using only the passages found";
      tone = "good";
    } else if (kind === "abstain") {
      detail = "No passage supported an answer";
      tone = "warn";
    }
    return { title: STEP_LABELS[kind] + (n ? ` (attempt ${n})` : ""), detail, tone };
  }

  function highlight(text, answer) {
    const words = new Set((answer.toLowerCase().match(/[a-z0-9$]+/g) || []).filter((w) => w.length > 2 && !STOP.has(w)));
    const sentences = text.match(/[^.!?]+[.!?]*\s*/g) || [text];
    let best = -1, bestScore = 1;
    sentences.forEach((s, i) => {
      const score = new Set((s.toLowerCase().match(/[a-z0-9$]+/g) || []).filter((w) => words.has(w))).size;
      if (score > bestScore) { best = i; bestScore = score; }
    });
    return sentences.map((s, i) => (i === best ? [h("mark", { text: s.trim() }), " "] : s)).flat();
  }

  function renderEvidence(turn) {
    const body = els.evidence;
    if (!turn) {
      body.replaceChildren(h("p", { class: "note", text: "Sources and the steps the agent took will appear here after you ask a question." }));
      return;
    }
    if (turn.status === "loading") {
      body.replaceChildren(h("p", { class: "note", text: "Working on it. The agent is searching and checking passages." }));
      return;
    }
    if (turn.status === "error") {
      body.replaceChildren(h("p", { class: "note", text: "There is no evidence for this question because the request failed." }));
      return;
    }

    const cited = turn.grounded ? citedIds(turn) : new Set();
    const summary = turn.grounded
      ? h("p", { class: "summary" }, h("span", { class: "verdict" }, icon("check"),
          `Answered from ${cited.size} ${cited.size === 1 ? "source" : "sources"}`))
      : h("p", { class: "summary" }, h("span", { class: "verdict none" }, icon("alert"), "Nothing in the documents answers this"),
          h("span", { class: "note", text: " Try different wording, or add the relevant document to data/docs." }));

    const steps = h("ol", { class: "steps" + (turn.fresh ? " reveal" : "") });
    turn.trace.forEach((raw, i) => {
      const s = parseStep(raw);
      steps.append(h("li", { class: s.tone, style: `--i:${i}` }, h("span", { class: "dot" }),
        h("div", { class: "t", text: s.title }), h("div", { class: "d", text: s.detail })));
    });
    turn.fresh = false;

    const nodes = [summary, h("h3", { text: "What the agent did" }), steps];
    if (turn.sources.length) {
      nodes.push(h("h3", { text: "Sources" }));
      for (const src of turn.sources) {
        const isCited = cited.has(src.id);
        nodes.push(h("section", { class: "source" + (isCited ? "" : " dim"), id: `s-${turn.id}-${src.id}` },
          h("header", {}, h("span", { class: "num", text: String(src.id) }),
            h("span", { class: "file", text: src.source }), h("span", { class: "sec", text: src.section })),
          h("p", {}, isCited ? highlight(src.snippet, turn.answer) : src.snippet),
          isCited ? null : h("div", { class: "tag", text: "Retrieved but not used in the answer" })));
      }
    }
    body.replaceChildren(...nodes);
  }

  function focusSource(turnId, srcId) {
    const card = document.getElementById(`s-${turnId}-${srcId}`);
    if (!card) return;
    card.scrollIntoView({ block: "nearest", behavior: reducedMotion() ? "auto" : "smooth" });
    card.classList.remove("flash");
    void card.offsetWidth;
    card.classList.add("flash");
  }

  function selectTurn(id, { open = false } = {}) {
    state.selectedId = id;
    state.turns.forEach(renderEntry);
    renderEvidence(state.turns.find((t) => t.id === id));
    if (open) els.pane.classList.add("open");
  }

  /* ---------- Asking ---------- */

  function describeError(status, data) {
    if (status === 422) return "Questions need to be between 3 and 500 characters.";
    if (typeof data.detail === "string") return data.detail;
    return `The server returned an error (${status}).`;
  }

  async function runTurn(turn) {
    turn.status = "loading";
    setBusy(true);
    selectTurn(turn.id);
    scrollToEntry(turn);
    try {
      const res = await fetch("/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: turn.question }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(describeError(res.status, data));
      Object.assign(turn, data, { status: "done", fresh: true });
    } catch (err) {
      turn.status = "error";
      turn.error = err instanceof TypeError
        ? "Can't reach the PolicyPilot server. Check that it is running."
        : err.message || "Something went wrong.";
    } finally {
      setBusy(false);
    }
    renderEntry(turn);
    if (state.selectedId === turn.id) renderEvidence(turn);
    scrollToEntry(turn);
  }

  function ask(question) {
    question = question.trim();
    if (question.length < 3 || state.busy) return;
    const turn = { id: state.nextId++, question, status: "loading", sources: [], trace: [], answer: "" };
    state.turns.push(turn);
    els.empty.hidden = true;
    els.reset.hidden = false;
    els.q.value = "";
    autosize();
    return runTurn(turn);
  }

  function retry(turn) {
    if (!state.busy) runTurn(turn);
  }

  function scrollToEntry(turn) {
    const el = document.getElementById(`t-${turn.id}`);
    if (el) el.scrollIntoView({ block: "start", behavior: reducedMotion() ? "auto" : "smooth" });
  }

  /* ---------- Composer ---------- */

  function setBusy(value) {
    state.busy = value;
    els.q.disabled = value;
    updateSend();
    if (!value) els.q.focus({ preventScroll: true });
  }

  function updateSend() {
    els.send.disabled = state.busy || els.q.value.trim().length < 3;
    const n = els.q.value.length;
    els.count.hidden = n < 400;
    els.count.textContent = `${n}/500`;
  }

  function autosize() {
    els.q.style.height = "auto";
    els.q.style.height = Math.min(els.q.scrollHeight, 160) + "px";
    updateSend();
  }

  els.q.addEventListener("input", autosize);
  els.q.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      ask(els.q.value);
    }
  });
  els.form.addEventListener("submit", (e) => { e.preventDefault(); ask(els.q.value); });

  els.reset.addEventListener("click", () => {
    state.turns = [];
    state.selectedId = null;
    els.stream.querySelectorAll(".entry").forEach((n) => n.remove());
    els.empty.hidden = false;
    els.reset.hidden = true;
    els.pane.classList.remove("open");
    renderEvidence(null);
    els.q.focus();
  });

  els.close.addEventListener("click", () => els.pane.classList.remove("open"));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") els.pane.classList.remove("open"); });

  /* ---------- Startup ---------- */

  for (const s of SUGGESTIONS) {
    els.index.append(h("button", { type: "button", class: "row", role: "listitem", onclick: () => ask(s.q) },
      h("span", { class: "doc", text: s.doc }), h("span", { class: "ask", text: s.q })));
  }

  fetch("/health")
    .then((r) => r.json())
    .then((info) => {
      const docs = (info.documents || []).length;
      els.status.append(h("span", { class: "chip", text: `${info.chunks} passages from ${docs} ${docs === 1 ? "document" : "documents"}` }));
      els.status.append(h("span", { class: "chip", text: info.embedding_backend === "sbert" ? "Semantic search" : "Keyword search" }));
      els.status.append(info.llm_provider === "mock"
        ? h("span", { class: "chip warn", title: "No LLM key is set. Answers are extracted from the documents, not written by a model.", text: "Offline mode" })
        : h("span", { class: "chip", text: `Model: ${info.llm_provider}` }));
    })
    .catch(() => els.status.append(h("span", { class: "chip warn", text: "Server unreachable" })));

  renderEvidence(null);
  els.q.focus();
})();
