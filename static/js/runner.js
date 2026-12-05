// QuantMath session runner: one engine for every mode.
//   auto  = type; moves on as soon as the answer is right (Enter skips)
//   enter = type and press Enter; no feedback until the end (empty Enter skips)
//   mcq   = press 1–4 or click an option; Space skips; no feedback until the end
// Timing uses performance.now() in the browser; the server re-checks everything on submit.
(function () {
  const cfg = window.RUN;
  const questions = JSON.parse(document.getElementById("questions").textContent);
  const limit = cfg.count ? Math.min(cfg.count, questions.length) : questions.length;

  const $ = (id) => document.getElementById(id);
  const $q = $("question"), $in = $("answer"), $opts = $("options");
  const $score = $("score"), $clock = $("clock"), $bar = $("timebar"), $fb = $("feedback");
  const $ticker = $("ticker"), $overlay = $("overlay"), $progress = $("progress");

  const attempts = [];
  let idx = 0, correct = 0, finished = false;
  let reviewing = false, hintUsed = false;          // solve style
  const $panel = $("panel"), $hintBtn = $("hint-btn"), $hint = $("hint"), $check = $("check-btn"), $idk = $("idk-btn");
  const t0 = performance.now();
  let qStart = t0;

  function parseNum(s) {
    s = String(s).trim().replace(/[,\s]/g, "").replace(/−/g, "-").replace(/%$/, "");
    if (!s || s === "-" || s === ".") return null;
    if (s.includes("/")) {
      const [n, d] = s.split("/");
      if (!d) return null;
      const v = Number(n) / Number(d);
      return isFinite(v) ? v : null;
    }
    const v = Number(s);
    return isFinite(v) ? v : null;
  }

  function show() {
    if (idx >= limit) return finish("done");
    const q = questions[idx];
    $q.textContent = q.p;
    $q.classList.toggle("long", q.p.length > 16 && cfg.style !== "solve");
    $q.classList.toggle("problem", cfg.style === "solve");
    if (cfg.style === "mcq") {
      $opts.innerHTML = "";
      q.o.forEach((text, i) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "opt";
        b.innerHTML = '<span class="k"></span><span class="v"></span>';
        b.querySelector(".k").textContent = i + 1;
        b.querySelector(".v").textContent = text;
        b.addEventListener("click", () => answer(text, false));
        $opts.appendChild(b);
      });
    } else {
      $in.value = "";
      $in.disabled = false;
      $in.focus();
    }
    if (cfg.style === "solve") {
      reviewing = false; hintUsed = false;
      $panel.hidden = true; $panel.innerHTML = "";
      $hint.hidden = true; $hint.textContent = q.h;
      $hintBtn.hidden = !q.h; $check.textContent = "Check"; $idk.hidden = false;
    }
    if ($progress) $progress.textContent = (idx + 1) + " / " + limit;
    qStart = performance.now();
  }

  function chip(text, note, color) {
    if (!$ticker) return;
    const c = document.createElement("div");
    c.textContent = text + "  ";
    const t = document.createElement("span");
    t.textContent = note;
    t.style.color = color;
    c.appendChild(t);
    $ticker.appendChild(c);
    while ($ticker.children.length > 5) $ticker.removeChild($ticker.firstChild);
  }

  function answer(given, skipped) {
    if (finished) return;
    const q = questions[idx];
    const ms = Math.round(performance.now() - qStart);
    attempts.push({ given: given, ms: ms, skipped: skipped });
    if (cfg.style === "auto") {
      const ok = !skipped;
      if (ok) correct++;
      $score.textContent = correct;
      $fb.textContent = ok ? "✓ " + (ms / 1000).toFixed(1) + "s" : "↷ skipped";
      $fb.style.color = ok ? "var(--up)" : "var(--muted)";
      chip(q.p.replace(/^≈ /, "") , ok ? (ms / 1000).toFixed(1) + "s" : "skipped", ok ? "var(--muted)" : "var(--down)");
      $in.classList.toggle("flash", ok);
      setTimeout(() => $in.classList.remove("flash"), 120);
    } else {
      $score.textContent = attempts.filter((a) => a.given !== "").length;
      $fb.textContent = given === "" ? "↷ skipped" : "answer saved";
      $fb.style.color = "var(--muted)";
    }
    idx++;
    show();
  }

  function solveCorrect(v, q) {
    if (v === null) return false;
    if (q.s === "log") return v > 0 && Math.abs(Math.log10(v / q.a)) <= Math.log10(q.f) + 1e-12;
    return Math.abs(v - q.a) <= q.t + 1e-9;
  }

  function solveCheck(given) {
    const q = questions[idx];
    const ms = Math.round(performance.now() - qStart);
    const ok = given !== "" && solveCorrect(parseNum(given), q);
    attempts.push({ given: given, ms: ms, skipped: given === "", hint: hintUsed });
    if (ok) correct++;
    $score.textContent = correct;
    reviewing = true;
    $in.disabled = true;
    $panel.hidden = false;
    const head = document.createElement("div");
    head.className = "verdict " + (ok ? "up" : given === "" ? "muted" : "down");
    head.textContent = ok ? "✓ Correct" : given === "" ? "Answer: " + q.as : "✗ Not quite. Answer: " + q.as;
    const body = document.createElement("p");
    body.className = "solution";
    body.textContent = q.sol;
    $panel.appendChild(head); $panel.appendChild(body);
    $hintBtn.hidden = true; $idk.hidden = true;
    $check.textContent = idx + 1 >= limit ? "Finish" : "Next →";
    $check.focus();
  }

  function solveAdvance() {
    idx++;
    show();
  }

  if (cfg.style === "solve") {
    $check.addEventListener("click", () => reviewing ? solveAdvance() : solveCheck($in.value.trim()));
    $idk.addEventListener("click", () => { if (!reviewing) solveCheck(""); });
    $hintBtn.addEventListener("click", () => { hintUsed = true; $hint.hidden = false; $hintBtn.hidden = true; $in.focus(); });
  }

  if ($in) {
    $in.addEventListener("input", () => {
      if (finished || cfg.style !== "auto") {
        if (cfg.style === "solve") $in.value = $in.value.replace(/[^0-9.\-\/,eE]/g, "");
        return;
      }
      const cleaned = $in.value.replace(/[^0-9.\-\/,]/g, "");
      if (cleaned !== $in.value) $in.value = cleaned;
      const v = parseNum(cleaned), q = questions[idx];
      if (v !== null && Math.abs(v - q.a) <= q.t + 1e-9) answer(cleaned, false);
    });
  }

  document.addEventListener("keydown", (e) => {
    if (finished) return;
    if (e.key === "Escape") { e.preventDefault(); return finish("quit"); }
    if (e.key === "Tab" && (cfg.style === "auto" || cfg.style === "enter")) { e.preventDefault(); finished = true; return $("again").submit(); }
    if (cfg.style === "mcq") {
      const n = parseInt(e.key, 10);
      const q = questions[idx];
      if (n >= 1 && n <= q.o.length) { e.preventDefault(); answer(q.o[n - 1], false); }
      else if (e.key === " ") { e.preventDefault(); answer("", true); }
      return;
    }
    if (cfg.style === "solve") {
      if (e.key === "Enter") {
        e.preventDefault();
        if (reviewing) solveAdvance();
        else if ($in.value.trim() !== "") solveCheck($in.value.trim());
      }
      return;
    }
    if (e.key === "Enter") {
      e.preventDefault();
      const v = $in.value.trim();
      if (cfg.style === "auto") answer(v, true);
      else answer(v, v === "");
    }
  });

  document.addEventListener("click", (e) => {
    if (!finished && $in && !e.target.closest("a, button")) $in.focus();
  });

  function tick() {
    if (finished) return;
    if (cfg.style === "solve") {
      const s = Math.floor((performance.now() - t0) / 1000);
      $clock.textContent = Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
      $bar.style.width = (100 * idx / limit) + "%";
      return requestAnimationFrame(tick);
    }
    const left = Math.max(0, cfg.duration * 1000 - (performance.now() - t0));
    const s = Math.ceil(left / 1000);
    $clock.textContent = Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
    $bar.style.width = (100 * left / (cfg.duration * 1000)) + "%";
    if (left <= 0) return finish("time");
    requestAnimationFrame(tick);
  }

  async function finish(reason) {
    if (finished && reason !== "done") return;
    finished = true;
    if ($in) $in.disabled = true;
    $overlay.classList.add("show");
    try {
      const res = await fetch(cfg.submitUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": cfg.csrf },
        body: JSON.stringify({ attempts: attempts, ended: reason }),
      });
      const data = await res.json();
      window.location = data.redirect;
    } catch (err) {
      $overlay.textContent = "Couldn't save results. Check your connection and reload.";
    }
  }

  // ---- touch devices: on-screen number pad instead of the phone keyboard
  const $pad = $("keypad");
  if ($pad && window.matchMedia("(pointer: coarse)").matches) {
    $pad.hidden = false;
    $in.setAttribute("inputmode", "none");
    $pad.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b || finished || $in.disabled && b.dataset.k !== "enter") return;
      const k = b.dataset.k;
      if (k === "enter") {
        document.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", cancelable: true }));
        return;
      }
      $in.value = k === "back" ? $in.value.slice(0, -1) : $in.value + k;
      $in.dispatchEvent(new Event("input"));
    });
  }
  const $skip = $("skip-btn");
  if ($skip) $skip.addEventListener("click", () => { if (!finished) answer("", true); });

  show();
  requestAnimationFrame(tick);
})();
