(() => {
  "use strict";
  const data = window.CIRCUIT_DATA;
  if (!data) {
    const bench = document.getElementById("workbench");
    const message = document.createElement("p");
    message.setAttribute("role", "alert");
    message.textContent = "Saved records could not load. Reload this page to try again; the linked repository retains the findings and exact data.";
    const retry = document.createElement("button");
    retry.textContent = "Reload saved records";
    retry.onclick = () => location.reload();
    bench.querySelector(".lab-shell").hidden = true;
    bench.append(message, retry);
    document.getElementById("result-lede").textContent = "Saved metrics are unavailable in this load. Read the repository findings while the records reload.";
    return;
  }
  const methods = {
    nominal: "Nominal circuit",
    conservative: "Conservative extension",
    fixed_order: "Fixed order",
  };
  const tasks = {
    tool_selection: "Tool selection",
    query_coverage: "Query coverage",
  };
  const budgetValues = [0, 0.5, 1, 2, 3, 5, 7];
  const fmt = (value) =>
    value === null || value === undefined
      ? "Undefined"
      : `${(value * 100).toFixed(1)}%`;
  const number = (value) => Number(value).toFixed(2);
  const delta = (value) =>
    value === null
      ? "Undefined"
      : `${value >= 0 ? "+" : ""}${(value * 100).toFixed(2)} pp`;
  const escape = (value) =>
    String(value).replace(
      /[&<>"']/g,
      (character) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[character],
    );
  const color = {
    nominal: "#25322f",
    conservative: "#704550",
    fixed_order: "#53635d",
  };
  let state = {
    task: "tool_selection",
    method: "nominal",
    budget: 2,
    selective: false,
    caseId: null,
    step: 0,
    query: "",
    onlyChanges: false,
  };
  let playing = false,
    timer = null;
  let motion = !matchMedia("(prefers-reduced-motion: reduce)").matches;
  const byId = (id) => document.getElementById(id);
  const key = () =>
    `${state.method}${state.selective ? "_selective" : ""}@${state.budget}`;
  const cases = () => data.cases.filter((item) => item.row.task === state.task);
  const selectedCase = () =>
    cases().find((item) => item.row.id === state.caseId) || cases()[0];
  const currentOutput = () => selectedCase().outputs[key()];
  function stop() {
    playing = false;
    clearTimeout(timer);
    timer = null;
  }
  function resetPath() {
    stop();
    state.step = 0;
  }
  function button(label, pressed, action) {
    const node = document.createElement("button");
    node.type = "button";
    node.textContent = label;
    node.setAttribute("aria-pressed", String(pressed));
    node.addEventListener("click", action);
    return node;
  }
  function renderControls() {
    byId("task-controls").replaceChildren(
      ...Object.entries(tasks).map(([task, name]) =>
        button(name, task === state.task, () => {
          state.task = task;
          state.caseId = null;
          resetPath();
          renderControls();
          renderCaseList();
          renderPath();
        }),
      ),
    );
    byId("method-controls").replaceChildren(
      ...Object.entries(methods).map(([method, name]) =>
        button(name, method === state.method, () => {
          state.method = method;
          resetPath();
          renderControls();
          renderPath();
        }),
      ),
    );
    byId("budget-controls").replaceChildren(
      ...budgetValues.map((budget) =>
        button(String(budget), state.budget === budget, () => {
          state.budget = budget;
          resetPath();
          renderControls();
          renderPath();
        }),
      ),
    );
  }
  function renderCaseList() {
    const available = cases().filter(
      (item) =>
        (!state.onlyChanges || item.primary_prediction_differs) &&
        [item.row.group, item.row.generator, item.row.difficulty]
          .join(" ")
          .toLowerCase()
          .includes(state.query.toLowerCase()),
    );
    byId("case-count").textContent =
      `${available.length} of ${cases().length} display cases. Stratified examples plus all primary prediction disagreements.`;
    if (
      state.onlyChanges &&
      available.length &&
      !available.some((item) => item.row.id === selectedCase().row.id)
    ) {
      state.caseId = available[0].row.id;
      resetPath();
    }
    const chosen = selectedCase();
    byId("case-list").replaceChildren(
      ...available.map((item) => {
        const node = button(
          item.row.group.slice(0, 14),
          item.row.id === chosen.row.id,
          () => {
            state.caseId = item.row.id;
            resetPath();
            renderCaseList();
            renderPath();
          },
        );
        const description = document.createElement("span");
        description.textContent = `${item.row.difficulty} · ${item.row.generator.replaceAll("_", " ")}${item.primary_prediction_differs ? " · primary prediction differs" : ""}`;
        node.append(description);
        return node;
      }),
    );
    if (!available.length) {
      const empty = document.createElement("p");
      empty.className = "empty";
      empty.textContent =
        "No matching display case. Clear the search or try a generator name.";
      byId("case-list").append(empty);
    }
  }
  function renderPath() {
    const item = selectedCase(),
      row = item.row,
      out = currentOutput();
    const total = out.path.length + 1,
      seen = Math.min(state.step, out.path.length),
      finished = state.step === total;
    let ternaryState = 3 ** 7 - 1;
    for (const judge of out.path.slice(0, seen))
      ternaryState += (row.answers[judge] - 2) * 3 ** judge;
    const probability =
      data.beliefs.label1_probability_by_ternary_state[
        Object.keys(tasks).indexOf(state.task)
      ][ternaryState];
    byId("case-meta").textContent =
      `${row.difficulty} / ${row.generator.replaceAll("_", " ")}`;
    byId("case-title").textContent = `Request ${row.group.slice(0, 16)}`;
    byId("case-purpose").textContent =
      state.task === "tool_selection"
        ? "Criterion: did the saved plan choose exactly the required tools?"
        : "Criterion: did the saved plan cover the required query?";
    byId("mode-label").textContent = methods[state.method];
    byId("step-status").textContent = `Step ${state.step} / ${total}`;
    byId("previous").disabled = state.step === 0;
    byId("next").disabled = finished;
    byId("play").textContent = playing
      ? "Pause"
      : finished
        ? "Replay path"
        : "Play path";
    byId("revealed").textContent = `${seen} / 7`;
    byId("belief").textContent = fmt(probability);
    byId("outcome").textContent = finished
      ? out.prediction < 0
        ? "Abstain"
        : `Predict ${out.prediction}`
      : "Still querying";
    byId("reference").textContent = finished
      ? `Programmatic reference: ${row.label}${out.prediction < 0 ? " · no prediction retained" : out.prediction === row.label ? " · agrees" : " · disagrees"}`
      : "Reference stays hidden until the circuit stops";
    const last = seen ? out.path[seen - 1] : null;
    byId("path-explanation").textContent = finished
      ? `${out.prediction < 0 ? "The shared abstain action is selected" : `The circuit stops and predicts ${out.prediction}`} after ${out.path.length} recorded verdict${out.path.length === 1 ? "" : "s"}. The displayed belief is the nominal fitted probability, including when the conservative policy chooses the action.`
      : last === null
        ? `${methods[state.method]} begins with no observed verdicts. Step forward to reveal its next requested judge; a zero-query policy stops immediately.`
        : `${data.summary.judges[last]} returned ${row.answers[last]}. The other ${7 - seen} saved verdict${7 - seen === 1 ? " remains" : "s remain"} unrevealed in this replay.`;
    drawPath(row, out, seen, finished);
    const revealed = out.path
      .slice(0, seen)
      .map(
        (judge) =>
          `<tr><th scope="row">${escape(data.summary.judges[judge])}</th><td>${row.answers[judge]}</td></tr>`,
      )
      .join("");
    byId("record-detail").innerHTML =
      `<table><caption>Only requested observations are shown</caption><thead><tr><th scope="col">Judge</th><th scope="col">Verdict</th></tr></thead><tbody>${revealed || '<tr><td colspan="2">No verdicts revealed</td></tr>'}</tbody></table><p class="small">Saved item ID: ${escape(row.id)}</p>${finished ? `<p class="small">Recorded final state: ${out.state}; verdict units: ${out.cost}</p>` : ""}`;
  }
  function drawPath(row, out, seen, finished) {
    const nodes = [
      { label: "Start", short: "∅", observed: true },
      ...out.path.map((judge, index) => ({
        label: data.summary.judges[judge],
        short: `J${judge + 1}`,
        observed: index < seen,
        answer: row.answers[judge],
        judge,
      })),
      {
        label: "Stop",
        short: finished
          ? out.prediction < 0
            ? "—"
            : String(out.prediction)
          : "?",
        observed: finished,
      },
    ];
    const width = Math.max(760, (nodes.length - 1) * 106 + 100),
      spacing = (width - 100) / (nodes.length - 1);
    const svg = byId("path-figure");
    svg.setAttribute("viewBox", `0 0 ${width} 240`);
    svg.setAttribute(
      "aria-label",
      `${out.path.length} requested judges; ${seen} verdicts revealed. ${finished ? (out.prediction < 0 ? "Circuit abstains" : `Predicts ${out.prediction}`) : "Replay in progress"}`,
    );
    svg.innerHTML = nodes
      .map((node, index) => {
        const x = 50 + index * spacing,
          y = 92 + (index % 2) * 28;
        let link = "";
        if (index) {
          const px = 50 + (index - 1) * spacing,
            py = 92 + ((index - 1) % 2) * 28;
          link = `<path d="M${px + 24},${py}C${x - 40},${py} ${px + 40},${y} ${x - 24},${y}" fill="none" stroke="${node.observed ? "#704550" : "#b5beb5"}" stroke-width="${node.observed ? 4 : 2}"/>`;
        }
        const fill = node.observed ? "#704550" : "#eef0ed";
        const text = node.observed ? "#f8f9f5" : "#53635d";
        return `${link}<circle cx="${x}" cy="${y}" r="24" fill="${fill}" stroke="${node.observed ? "#704550" : "#b5beb5"}" stroke-width="2"/><text x="${x}" y="${y + 5}" text-anchor="middle" style="fill:${text};font-weight:600">${escape(node.short)}</text><text x="${x}" y="${y + 51}" text-anchor="middle" style="font-size:calc(12px * var(--font-scale))">${index && index < nodes.length - 1 ? `Judge ${node.judge + 1}` : node.label}</text>${node.answer !== undefined && node.observed ? `<text x="${x}" y="${y + 73}" text-anchor="middle" style="font-size:calc(13px * var(--font-scale));fill:#704550">verdict ${node.answer}</text>` : ""}`;
      })
      .join("");
  }
  function playTick() {
    const total = currentOutput().path.length + 1;
    if (state.step >= total) {
      stop();
      renderPath();
      return;
    }
    state.step += 1;
    renderPath();
    if (state.step === total) {
      stop();
      renderPath();
    } else timer = setTimeout(playTick, motion ? 1050 : 450);
  }
  function renderResults() {
    const summary = data.summary;
    const primary = (method) =>
      summary.curves.find(
        (item) => item.method === method && item.budget === 2,
      );
    const nominal = primary("nominal").metrics,
      robust = primary("conservative").metrics;
    byId("result-lede").textContent =
      summary.extension_met_all_success_conditions
        ? "The conservative extension met all three predeclared conditions on this reduced heldout study."
        : "The conservative extension did not meet all three predeclared conditions. The individual tradeoffs are below.";
    byId("primary-finding").innerHTML =
      `<div><strong class="primary-answer">${summary.extension_met_all_success_conditions ? "The frozen target was met" : "The frozen target was missed"}</strong><p>Budget 2 · measured on ${summary.splits.test.base_ids} heldout base groups</p></div><div><strong>${delta(summary.primary_delta.worst_difficulty_ba)}</strong><p>Worst eligible difficulty-slice balanced accuracy<br>Target: at least +1 pp</p></div><div><strong>${number(robust.mean_cost)}</strong><p>Realized mean verdict units<br>Limit: 2.10</p></div>`;
    byId("decision-audit").textContent =
      `The conservative policy changes ${data.primary_audit.changed_paths.toLocaleString()} query paths and ${data.primary_audit.changed_predictions} predictions: ${data.primary_audit.fixes} fixes and ${data.primary_audit.regressions} regressions. Macro balanced accuracy changes by ${delta(summary.primary_delta.macro_ba)}. At this operating point, nominal and fixed-order predictions and paths are identical; adaptive ordering adds no measured gain here.`;
    drawFrontier();
    drawSlices(primary("nominal"), primary("conservative"));
    drawCorrelation();
    byId("frontier-table").innerHTML =
      `<table><caption>Forced-prediction circuits and fixed references. A reference costing more than a chosen budget is infeasible at that budget.</caption><thead><tr><th scope="col">Method</th><th scope="col">Dev budget</th><th scope="col">Test cost</th><th scope="col">Macro BA</th><th scope="col">Worst slice BA</th></tr></thead><tbody>${summary.curves
        .filter((item) => !item.method.includes("selective"))
        .map(
          (item) =>
            `<tr><th scope="row">${escape(methods[item.method] || (item.method.startsWith("judge_") ? summary.judges[Number(item.method.slice(6))] : item.method.replaceAll("_", " ")))}</th><td>${item.budget === null ? "Fixed reference" : item.budget}</td><td>${number(item.metrics.mean_cost)}</td><td>${fmt(item.metrics.macro_balanced_accuracy)}</td><td>${fmt(item.metrics.worst_eligible_difficulty_ba)}</td></tr>`,
        )
        .join("")}</tbody></table>`;
    const selective = summary.curves.filter(
      (item) =>
        [
          "nominal_selective",
          "conservative_selective",
          "fixed_order_selective",
        ].includes(item.method) && item.budget === 2,
    );
    const interval = summary.paired_group_bootstrap_95;
    byId("stress-details").innerHTML =
      `<h3 style="margin-top:24px">Shared abstain loss, budget 2</h3><div class="table-scroll" tabindex="0" role="region" aria-label="Selective results"><table><thead><tr><th scope="col">Method</th><th scope="col">Coverage</th><th scope="col">Retained accuracy</th><th scope="col">Correct retained fraction</th><th scope="col">Mean cost</th></tr></thead><tbody>${selective.map((item) => `<tr><th scope="row">${escape(item.method.replaceAll("_", " "))}</th><td>${fmt(item.metrics.coverage)}</td><td>${fmt(item.metrics.retained_accuracy)}</td><td>${fmt(item.metrics.correct_retained_fraction)}</td><td>${number(item.metrics.mean_cost)}</td></tr>`).join("")}</tbody></table></div><p class="small">An undefined retained score means no appropriate retained examples, not 100% accuracy. More rejection alone is not an improvement.</p><h3 style="margin-top:32px">Primary paired uncertainty</h3><p class="small">1,000 whole-test-group bootstrap draws. Macro BA difference: ${delta(interval.macro_balanced_accuracy.lower_95)} to ${delta(interval.macro_balanced_accuracy.upper_95)}. Worst eligible slice difference: ${delta(interval.worst_eligible_difficulty_ba.lower_95)} to ${delta(interval.worst_eligible_difficulty_ba.upper_95)}. Undefined draws omitted: ${interval.worst_eligible_difficulty_ba.omitted_draws}.</p><div class="table-scroll" tabindex="0" role="region" aria-label="Observed mixture stress"><table><caption>Each focus receives 80% weight; all remaining observed rows share 20%. Policies stay fixed.</caption><thead><tr><th scope="col">Focus</th><th scope="col">Nominal macro BA</th><th scope="col">Conservative macro BA</th><th scope="col">Conservative cost</th></tr></thead><tbody>${summary.mixture_stress.nominal.map((item, index) => `<tr><th scope="row">${escape(item.focus)}</th><td>${fmt(item.macro_balanced_accuracy)}</td><td>${fmt(summary.mixture_stress.conservative[index].macro_balanced_accuracy)}</td><td>${number(summary.mixture_stress.conservative[index].mean_cost)}</td></tr>`).join("")}</tbody></table></div><p class="small">With the nominal budget-2 path fixed, doubling one judge’s verdict-unit cost gives realized mean costs from ${number(Math.min(...summary.cost_stress.filter((item) => item.budget === 2 && item.cost_multiplier === 2).map((item) => item.realized_mean_cost)))} to ${number(Math.max(...summary.cost_stress.filter((item) => item.budget === 2 && item.cost_multiplier === 2).map((item) => item.realized_mean_cost)))} units. This is cost misspecification, not a live billing estimate.</p>`;
  }
  function drawFrontier() {
    const plot = byId("frontier-chart"),
      records = data.summary.curves.filter((item) =>
        Object.keys(methods).includes(item.method),
      );
    const min = Math.min(
      ...records.map((item) => item.metrics.macro_balanced_accuracy),
    );
    const ymin = Math.min(0.5, Math.floor(min * 10) / 10),
      ymax = 1;
    const x = (value) => 80 + (value / 7) * 860,
      y = (value) => 350 - ((value - ymin) / (ymax - ymin)) * 300;
    let content = "";
    for (let tick = ymin; tick <= 1.001; tick += 0.1)
      content += `<path d="M80 ${y(tick)}H940" stroke="#b5beb5" stroke-width="1"/><text x="64" y="${y(tick) + 5}" text-anchor="end">${Math.round(tick * 100)}%</text>`;
    for (const tick of [0, 1, 2, 3, 5, 7])
      content += `<text x="${x(tick)}" y="380" text-anchor="middle">${tick}</text>`;
    for (const method of ["fixed_order", "nominal", "conservative"]) {
      const points = records.filter((item) => item.method === method);
      content += `<polyline points="${points.map((item) => `${x(item.metrics.mean_cost)},${y(item.metrics.macro_balanced_accuracy)}`).join(" ")}" fill="none" stroke="${color[method]}" stroke-width="${method === "conservative" ? 4 : 2.5}" ${method === "fixed_order" ? 'stroke-dasharray="6 5"' : ""}/>`;
      content += points
        .map(
          (item) =>
            `<circle cx="${x(item.metrics.mean_cost)}" cy="${y(item.metrics.macro_balanced_accuracy)}" r="${item.budget === 2 ? 7 : 4}" fill="${color[method]}" stroke="#f8f9f5" stroke-width="2"><title>${methods[method]}, development budget ${item.budget}: test cost ${number(item.metrics.mean_cost)}, macro BA ${fmt(item.metrics.macro_balanced_accuracy)}</title></circle>`,
        )
        .join("");
    }
    content +=
      '<text x="510" y="422" text-anchor="middle">Realized mean recorded verdicts per criterion</text>';
    plot.innerHTML = content;
    plot.setAttribute(
      "aria-label",
      "Test macro balanced accuracy against realized mean cost for nominal, conservative and fixed-order policies. Exact values in the following table.",
    );
  }
  function drawSlices(a, b) {
    const rows = a.metrics.by_difficulty;
    let content = "";
    rows.forEach((item, index) => {
      const next = b.metrics.by_difficulty[index],
        y = 40 + index * 60;
      const label = `${item.task === "tool_selection" ? "Tools" : "Coverage"} / ${item.difficulty}`;
      const change = next.balanced_accuracy === null || item.balanced_accuracy === null ? null : (next.balanced_accuracy - item.balanced_accuracy) * 100;
      const endpoint = change === null ? 415 : 415 + change * 205;
      content += `<text x="0" y="${y + 5}" style="font-size:calc(14px * var(--font-scale))">${escape(label)}</text><path d="M210 ${y}H620" stroke="#b5beb5"/>`;
      if (change !== null) content += `<rect x="${Math.min(415, endpoint)}" y="${y - 6}" width="${Math.max(2, Math.abs(endpoint - 415))}" height="12" rx="2" fill="${change < 0 ? '#25322f' : '#704550'}"/><text x="${endpoint + (change < 0 ? -12 : 12)}" y="${y + 5}" text-anchor="${change < 0 ? 'end' : 'start'}" style="font-size:calc(13px * var(--font-scale))">${change > 0 ? '+' : ''}${change.toFixed(2)}</text>`;
    });
    content += '<path d="M415 12V360" stroke="#53635d"/><text x="210" y="388" text-anchor="middle" style="font-size:calc(13px * var(--font-scale))">−1 pp</text><text x="415" y="388" text-anchor="middle" style="font-size:calc(13px * var(--font-scale))">0</text><text x="620" y="388" text-anchor="middle" style="font-size:calc(13px * var(--font-scale))">+1 pp</text><text x="415" y="423" text-anchor="middle" style="font-size:calc(13px * var(--font-scale))">Conservative minus nominal</text>';
    const svg = byId("slice-chart");
    svg.innerHTML = content;
    svg.setAttribute('aria-label', 'Change in criterion-by-difficulty balanced accuracy, conservative minus nominal at budget 2, in percentage points. Signed bars show improvements, declines and unchanged slices. Exact scores and eligibility are in the following table.');
    byId("slice-table").innerHTML =
      `<table><thead><tr><th scope="col">Slice</th><th scope="col">Class 0 / 1</th><th scope="col">Eligible</th><th scope="col">Nominal BA</th><th scope="col">Conservative BA</th></tr></thead><tbody>${rows.map((item, index) => `<tr><th scope="row">${escape(item.task)} / ${escape(item.difficulty)}</th><td>${item.classes.join(" / ")}</td><td>${item.eligible ? "Yes" : "No"}</td><td>${fmt(item.balanced_accuracy)}</td><td>${fmt(b.metrics.by_difficulty[index].balanced_accuracy)}</td></tr>`).join("")}</tbody></table>`;
  }
  function drawCorrelation() {
    const matrix = data.summary.test_judge_error_correlation;
    let content = "";
    for (let i = 0; i < 7; i++) {
      content += `<text x="82" y="${49 + i * 46}" text-anchor="end">J${i + 1}</text><text x="${123 + i * 46}" y="20" text-anchor="middle">J${i + 1}</text>`;
      for (let j = 0; j < 7; j++) {
        const value = matrix[i][j],
          strength = value === null ? 0 : Math.min(1, Math.abs(value));
        content += `<rect x="${100 + j * 46}" y="${28 + i * 46}" width="42" height="42" rx="4" fill="${value !== null && value < 0 ? "#53635d" : "#704550"}" opacity="${0.08 + strength * 0.86}"><title>${escape(data.summary.judges[i])} / ${escape(data.summary.judges[j])}: ${value === null ? "undefined" : value.toFixed(3)}</title></rect>`;
      }
    }
    content +=
      '<text x="100" y="396" style="font-size:calc(13px * var(--font-scale))">Darker means a stronger relationship</text><text x="100" y="420" style="font-size:calc(13px * var(--font-scale))">Mulberry: positive · grey: negative</text>';
    const svg = byId("correlation-chart");
    svg.innerHTML = content;
    svg.setAttribute(
      "aria-label",
      "Seven by seven test judge-error correlation heatmap. Judges are numbered in the exact table below; darker cells mean stronger association.",
    );
    byId("correlation-table").innerHTML =
      `<table><caption>${data.summary.judges.map((name, index) => `J${index + 1}: ${escape(name)}`).join("; ")}</caption><thead><tr><th scope="col">Judge</th>${matrix.map((_, index) => `<th scope="col">J${index + 1}</th>`).join("")}</tr></thead><tbody>${matrix.map((row, index) => `<tr><th scope="row">J${index + 1}</th>${row.map((value) => `<td>${value === null ? "Undefined" : value.toFixed(3)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  }
  function wire() {
    byId("motion").setAttribute("aria-pressed", String(motion));
    byId("motion").textContent = motion ? "Motion on" : "Motion off";
    document.documentElement.classList.toggle("motion-off", !motion);
    byId("motion").onclick = () => {
      motion = !motion;
      stop();
      wire();
      renderPath();
    };
    byId("replay-hero").onclick = () => {
      if (!motion) return;
      const route = document.querySelector(".hero-route");
      route.style.animation = "none";
      void route.getBoundingClientRect();
      route.style.animation = "";
    };
    byId("only-changes").checked = state.onlyChanges;
    byId("only-changes").onchange = (event) => {
      state.onlyChanges = event.target.checked;
      resetPath();
      renderCaseList();
      renderPath();
    };
    byId("case-search").value = state.query;
    byId("case-search").oninput = (event) => {
      state.query = event.target.value;
      renderCaseList();
    };
    byId("selective").checked = state.selective;
    byId("selective").onchange = (event) => {
      state.selective = event.target.checked;
      resetPath();
      renderPath();
    };
    byId("previous").onclick = () => {
      stop();
      state.step = Math.max(0, state.step - 1);
      renderPath();
    };
    byId("next").onclick = () => {
      stop();
      state.step = Math.min(currentOutput().path.length + 1, state.step + 1);
      renderPath();
    };
    byId("restart").onclick = () => {
      resetPath();
      renderPath();
    };
    byId("play").onclick = () => {
      if (playing) {
        stop();
        renderPath();
        return;
      }
      if (state.step === currentOutput().path.length + 1) state.step = 0;
      playing = true;
      playTick();
    };
    renderControls();
    renderCaseList();
    renderPath();
    renderResults();
  }
  function resizeText() {
    const scale = parseFloat(
      document.documentElement.style.getPropertyValue("--font-scale") || "1",
    );
    document.documentElement.classList.toggle("large-type", scale >= 1.5);
  }
  document.addEventListener("ui-content-restored", () => {
    stop();
    wire();
    resizeText();
  });
  document.addEventListener("ui-font-scale", resizeText);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      stop();
      if (byId("play")) renderPath();
    }
  });
  wire();
  resizeText();
})();
