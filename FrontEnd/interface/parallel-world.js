(() => {
  "use strict";
  // Curated design examples, not a prediction engine. Coordinates belong to
  // these exact source stills; a different frame requires new manual anchors.
  const scenes = [
    {
      id: "catch", number: "01", time: "00:02.80", image: "catch.png",
      frameTitle: "接球面对扑防的瞬间", shortTitle: "接球后，继续转移？",
      shortDescription: "克里斯蒂 → 底角佛拉格",
      alt: "克里斯蒂接球、史密斯扑防，佛拉格位于近侧底角的原片定格",
      title: "如果继续转移，<br />把球交给底角？",
      deck: "让防守再移动一次，观察接球窗口能否出现。",
      original: "克里斯蒂接球后选择突破，近筐尝试受到防守干扰。",
      players: [["1631108", "克里斯蒂", "传球发起"], ["1642843", "佛拉格", "底角接应"]],
      clock: "约 12 秒", constraint: "还有组织时间，但转移前需要看清防守站位。",
      opportunity: "尝试把球转向底角，让防守从持球人向接应点移动。",
      condition: "克里斯蒂要及时出球，佛拉格也需要形成清晰的接球角度。",
      risk: "奥科吉在附近，可能截断路线或及时扑到接球人面前。",
      steps: [
        ["接到球，不等于得到空位", "史密斯已经扑向克里斯蒂。先看持球人和底角接应点，再决定是否继续转移。", "先看扑防与底角位置，寻找另一条进攻入口。"],
        ["尝试把球转向底角", "虚线表示假设传球。佛拉格需要调整接球角度；这条路线是否能通过，还取决于防守。", "假如继续转移：球到达底角之前，需要先形成传球窗口。"],
        ["防守同样可以换一个选择", "奥科吉可能向底角移动，也可能伸手干扰传球。换一个接球点，不代表防守压力就会消失。", "再看奥科吉：他可能轮转，也可能直接干扰传球。"]
      ],
      handler: [666, 1000], receiver: [1710, 945], defender: [1467, 795],
      handlerLabel: [560, 615, "克里斯蒂"], receiverLabel: [1670, 525, "佛拉格"],
      target: [1650, 990],
      move: "M 1740 975 Q 1730 1010 1665 1000",
      pass: "M 775 1010 Q 1180 930 1585 985", passEnd: [1585, 985, 7],
      defense: "M 1507 835 Q 1575 866 1615 920", defenseEnd: [1615, 920, 53],
      routeLabel: [1040, 926, "假设：转移到底角"], riskLabel: [1430, 590, "可能轮转 / 干扰"],
    },
    {
      id: "screen", number: "02", time: "00:11.75", image: "screen.png",
      frameTitle: "借掩护启动的瞬间", shortTitle: "掩护后，提前出球？",
      shortDescription: "克里斯蒂 → 顺下鲍威尔",
      alt: "克里斯蒂借鲍威尔掩护启动，史密斯追防、卡佩拉在内侧的原片定格",
      title: "如果提前交球，<br />让鲍威尔顺下？",
      deck: "把持球人的压力，变成两个人的配合问题。",
      original: "克里斯蒂借掩护横移，随后在两人干扰下出手三分。",
      players: [["1631108", "克里斯蒂", "提前出球"], ["203939", "鲍威尔", "顺下接应"]],
      clock: "约 3.5 秒", constraint: "进攻时间很短，接球与终结必须连续完成。",
      opportunity: "尝试把球送到防守身后，让顺下球员成为新的进攻接应点。",
      condition: "鲍威尔须先脱离掩护，形成接球角度；持球人也要及时看到窗口。",
      risk: "卡佩拉紧邻内侧，篮下还有帮助防守。接到球之后仍可能受到封堵。",
      steps: [
        ["先看掩护双方的位置", "克里斯蒂正准备借掩护横移，鲍威尔仍在掩护位置。此时不能直接把内线标成一个空位。", "先点亮持球人与掩护人，选择从这一刻分岔。"],
        ["先有接球点，再有传球路线", "假设鲍威尔提前结束掩护并顺下，克里斯蒂再尝试交球。绿色箭头是跑动，黄色虚线是条件式传球。", "先形成接球点，再尝试把球送到防守身后。"],
        ["把防守与时间一起算进去", "卡佩拉可能回收保护内线，篮下也有帮助防守。只剩约 3.5 秒，接球与终结必须连贯完成。", "内线依然有人：另一种选择，也有另一组难题。"]
      ],
      handler: [1322, 896], receiver: [920, 865], defender: [1030, 798],
      handlerLabel: [1340, 601, "克里斯蒂"], receiverLabel: [803, 590, "鲍威尔"],
      target: [1140, 614],
      move: "M 908 827 Q 932 690 1085 638",
      pass: "M 1222 886 Q 1198 742 1154 661", passEnd: [1154, 661, -119],
      defense: "M 1054 750 Q 1080 693 1120 664", defenseEnd: [1120, 664, -36],
      routeLabel: [632, 720, "假设：提前顺下"], riskLabel: [1168, 515, "可能回收保护内线"],
    },
  ];
  const $ = (selector) => document.querySelector(selector);
  const stage = $("[data-stage]");
  const tactics = $("[data-tactics]");
  const frameImage = $("[data-frame-image]");
  const stepButtons = [...document.querySelectorAll("[data-step-button]")];
  const modeButtons = [...document.querySelectorAll("[data-mode]")];
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let scene = scenes[1];
  let step = 1;
  let mode = "alternative";
  let timer = null;
  let playing = false;
  let paused = false;
  let imageReady = false;

  function label([x, y, text], color = "#fff", width = text.length * 29 + 32) {
    return `<g transform="translate(${x} ${y})"><rect x="-${width / 2}" y="-29" width="${width}" height="47" rx="8" fill="#0b1725" fill-opacity=".94" stroke="${color}" stroke-opacity=".65"/><text text-anchor="middle" dominant-baseline="middle" y="-4" fill="${color}" class="route-label">${text}</text></g>`;
  }
  function halo([x, y], type, rx = 76) {
    return `<ellipse cx="${x}" cy="${y}" rx="${rx + 5}" ry="27" fill="none" stroke="#08111d" stroke-width="13"/><ellipse cx="${x}" cy="${y}" rx="${rx}" ry="23" class="${type}"/>`;
  }
  function head([x, y, angle], color, timing = "") {
    return `<path class="pass-head ${timing}" d="M -40 -24 L 13 0 L -40 24 L -27 0 Z" transform="translate(${x} ${y}) rotate(${angle})" fill="${color}" stroke="#08111d" stroke-width="4" stroke-linejoin="round"/>`;
  }
  function buildOverlay() {
    tactics.innerHTML = `<defs><marker id="move-head" markerWidth="3.8" markerHeight="3.8" refX="2.5" refY="1.9" orient="auto"><path d="M .2 .2 L 3.2 1.9 L .2 3.6 L .9 1.9 Z" fill="#65e4c1" stroke="#08111d" stroke-width=".15"/></marker></defs>
      <g class="layer" data-layer="0">${halo(scene.handler, "handler-halo")}${halo(scene.receiver, "ground-halo")}${label(scene.handlerLabel, "#ffd168")}${label(scene.receiverLabel, "#65e4c1")}</g>
      <g class="layer" data-layer="1"><ellipse cx="${scene.target[0]}" cy="${scene.target[1]}" rx="85" ry="30" fill="#65e4c128" stroke="#65e4c1" stroke-width="4" stroke-dasharray="10 10"/>
      <path d="${scene.move}" fill="none" stroke="#08111d" stroke-width="30" stroke-linecap="round" class="route-draw" pathLength="1"/>
      <path d="${scene.move}" fill="none" stroke="#65e4c1" stroke-width="20" stroke-linecap="round" marker-end="url(#move-head)" class="route-draw" pathLength="1"/>
      <mask id="pass-reveal" maskUnits="userSpaceOnUse" x="0" y="0" width="1920" height="1080"><path d="${scene.pass}" fill="none" stroke="white" stroke-width="42" stroke-linecap="round" class="route-draw pass-path" pathLength="1"/></mask>
      <g mask="url(#pass-reveal)"><path d="${scene.pass}" fill="none" stroke="#08111d" stroke-width="18" stroke-linecap="round"/>
      <path d="${scene.pass}" fill="none" stroke="#ffd168" stroke-width="11" stroke-dasharray="22 17" stroke-linecap="round"/></g>${head(scene.passEnd, "#ffd168", "transmission-head")}${label(scene.routeLabel, "#65e4c1")}</g>
      <g class="layer" data-layer="2">${halo(scene.defender, "defender-halo", 63)}<path d="${scene.defense}" fill="none" stroke="#08111d" stroke-width="21" class="route-draw" pathLength="1"/><path d="${scene.defense}" fill="none" stroke="#ff526c" stroke-width="13" class="route-draw" pathLength="1"/>${head(scene.defenseEnd, "#ff526c")}${label(scene.riskLabel, "#ff6b81")}</g>`;
  }

  function stopPlayback() {
    window.clearTimeout(timer);
    timer = null;
    playing = false;
  }
  function update() {
    const original = mode === "original";
    stage.classList.toggle("is-original", original);
    stage.dataset.step = String(step);
    document.querySelectorAll("[data-layer]").forEach((layer) => layer.classList.toggle("is-visible", Number(layer.dataset.layer) <= step));
    stepButtons.forEach((button, index) => {
      button.toggleAttribute("aria-current", !original && index === step);
      if (!original && index === step) button.setAttribute("aria-current", "step");
    });
    modeButtons.forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.mode === mode)));
    $("[data-caption-index]").textContent = original ? "原画面" : `0${step + 1} / 03`;
    $("[data-caption]").textContent = original ? scene.original : scene.steps[step][2];
    $("[data-view-badge]").textContent = original ? "真实回合 · 原片定格" : "假设推演 · 路线示意";
    $("[data-reading-label]").textContent = original ? "原画面 / 实际选择" : `0${step + 1} / ${["看清局面", "换一条路线", "防守会怎样"][step]}`;
    $("[data-reading-title]").textContent = original ? "回到同一个决策瞬间" : scene.steps[step][0];
    $("[data-reading-body]").textContent = original ? scene.original : scene.steps[step][1];
    $("[data-play-icon]").textContent = playing ? "Ⅱ" : "▶";
    $("[data-play-label]").textContent = playing ? "暂停预演" : paused ? "继续预演" : step === 2 && !original ? "重新播放预演" : "播放完整预演";
  }
  function setStep(next) { step = next; update(); }
  function advance() {
    timer = window.setTimeout(() => {
      if (step < 2) { setStep(step + 1); advance(); }
      else { stopPlayback(); paused = false; update(); }
    }, 3600);
  }
  function selectScene(next) {
    stopPlayback(); paused = false; imageReady = false;
    scene = next; step = 1; mode = "alternative";
    $("[data-asset-error]").hidden = true;
    setControlsDisabled(true);
    frameImage.alt = scene.alt;
    frameImage.src = `./assets/parallel-world/${scene.image}`;
    $("[data-frame-title]").textContent = scene.frameTitle;
    $("[data-source-time]").textContent = scene.time;
    $("[data-scenario-number]").textContent = scene.number;
    $("[data-scenario-title]").innerHTML = scene.title;
    $("[data-scenario-deck]").textContent = scene.deck;
    $("[data-original-choice]").textContent = scene.original;
    $("[data-choice-pair]").innerHTML = scene.players.map(([id, name, action], index) => `${index ? '<span class="pair-arrow" aria-hidden="true">→</span>' : ''}<div class="choice-player"><img src="./assets/players/${id}.png" alt=""/><div><strong>${name}</strong><small>${action}</small></div></div>`).join("");
    ["clock", "constraint", "opportunity", "condition", "risk"].forEach((key) => $(`[data-${key}]`).textContent = scene[key]);
    document.querySelectorAll("[data-scene]").forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.scene === scene.id)));
    buildOverlay(); update();
  }
  function setControlsDisabled(disabled) {
    [$("[data-play]"), $("[data-reset]"), ...stepButtons, ...modeButtons].forEach((button) => button.disabled = disabled);
  }
  frameImage.addEventListener("load", () => { imageReady = true; setControlsDisabled(false); $("[data-asset-error]").hidden = true; });
  frameImage.addEventListener("error", () => { imageReady = false; stopPlayback(); paused = false; setControlsDisabled(true); $("[data-asset-error]").hidden = false; update(); });
  $("[data-frame-options]").innerHTML = scenes.map((item) => `<button type="button" class="frame-option" data-scene="${item.id}" aria-pressed="false"><img src="./assets/parallel-world/${item.image}" alt=""/><span class="frame-option-copy"><span>${item.number} · 原片 ${item.time}</span><strong>${item.shortTitle}</strong><small>${item.shortDescription}</small></span><i class="selected-dot" aria-hidden="true"></i></button>`).join("");
  document.querySelectorAll("[data-scene]").forEach((button) => button.addEventListener("click", () => selectScene(scenes.find((item) => item.id === button.dataset.scene))));
  modeButtons.forEach((button) => button.addEventListener("click", () => { stopPlayback(); paused = false; mode = button.dataset.mode; update(); }));
  stepButtons.forEach((button) => button.addEventListener("click", () => { stopPlayback(); paused = false; mode = "alternative"; setStep(Number(button.dataset.stepButton)); }));
  $("[data-reset]").addEventListener("click", () => { stopPlayback(); paused = false; mode = "alternative"; setStep(0); });
  $("[data-play]").addEventListener("click", () => {
    if (!imageReady) return;
    if (playing) { stopPlayback(); paused = true; update(); return; }
    mode = "alternative";
    if (!paused) step = 0;
    paused = false; playing = true; update(); advance();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && playing) { stopPlayback(); paused = true; update(); }
  });
  window.addEventListener("pagehide", stopPlayback);
  // Motion preference affects SVG transitions via CSS; timed playback is
  // always explicitly requested, and every phase can be inspected manually.
  reducedMotion.addEventListener("change", () => { stopPlayback(); paused = false; update(); });
  selectScene(scene);

  if (document.documentElement.classList.contains("is-embedded") && window.parent !== window) {
    const main = document.querySelector("main");
    const send = (message) => window.parent.postMessage(message, location.origin);
    const measure = () => send({ type: "courtside:parallel-size", height: Math.ceil(main.getBoundingClientRect().height) + 2 });
    new ResizeObserver(measure).observe(main);
    main.addEventListener("click", (event) => {
      if (event.target.closest("button")) send({ type: "courtside:parallel-interact" });
    });
    window.addEventListener("message", (event) => {
      if (event.origin !== location.origin || event.source !== window.parent) return;
      if (event.data?.type === "courtside:parallel-measure") measure();
      if (event.data?.type === "courtside:parallel-pause" && playing) {
        stopPlayback(); paused = true; update();
      }
    });
    measure();
  }
})();
