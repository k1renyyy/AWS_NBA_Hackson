(() => {
  "use strict";
  const clips = [
    { id: "catch", number: "01", time: "00:02.80", title: "如果接球后，继续转移给底角佛拉格？", shortTitle: "接球后，继续转移到底角？" },
    { id: "screen", number: "02", time: "00:11.75", title: "如果提前交球，让鲍威尔顺下？", shortTitle: "掩护后，提前交球给鲍威尔？" },
  ];
  const video = document.querySelector("[data-parallel-video]");
  const title = document.querySelector("[data-video-title]");
  const start = document.querySelector("[data-video-start]");
  const replay = document.querySelector("[data-video-replay]");
  const error = document.querySelector("[data-video-error]");
  const embedded = document.documentElement.classList.contains("is-embedded") && window.parent !== window;
  let current = clips[1];
  let failed = false;
  const send = (message) => {
    if (embedded) window.parent.postMessage(message, location.origin);
  };

  function updateControls() {
    start.hidden = failed || !video.paused || (video.currentTime > .05 && !video.ended);
    replay.disabled = failed;
  }
  function selectClip(clip) {
    video.pause();
    current = clip;
    failed = false;
    error.hidden = true;
    title.textContent = clip.title;
    video.setAttribute("aria-label", `平行世界解说视频：${clip.title}`);
    video.poster = `./assets/parallel-world/${clip.id}.png`;
    video.src = `./assets/parallel-world/${clip.id}-explained.mp4`;
    // Loading a new source resets the clock without changing volume or mute.
    video.load();
    document.querySelectorAll("[data-clip]").forEach((button) => {
      button.setAttribute("aria-pressed", String(button.dataset.clip === clip.id));
    });
    updateControls();
  }
  async function playFromStart() {
    if (failed) return;
    if (video.readyState > 0) video.currentTime = 0;
    try {
      await video.play();
    } catch (reason) {
      // A rapid scene switch legitimately aborts the pending play request.
      if (reason.name === "AbortError") return;
      if (video.error) {
        failed = true;
        error.hidden = false;
      }
      updateControls();
    }
  }
  document.querySelector("[data-clip-options]").innerHTML = clips.map((clip) => `
    <button class="clip-option" type="button" data-clip="${clip.id}" aria-pressed="false">
      <span class="clip-thumb"><img src="./assets/parallel-world/${clip.id}.png" alt=""/><span aria-hidden="true">▶</span></span>
      <span class="clip-copy"><small>${clip.number} · 原片 ${clip.time}</small><strong>${clip.shortTitle}</strong></span>
      <span class="clip-state" aria-hidden="true"></span>
    </button>`).join("");
  document.querySelectorAll("[data-clip]").forEach((button) => button.addEventListener("click", () => {
    const clip = clips.find((item) => item.id === button.dataset.clip);
    if (clip.id !== current.id) selectClip(clip);
    send({ type: "courtside:parallel-interact" });
  }));
  start.addEventListener("click", playFromStart);
  replay.addEventListener("click", playFromStart);
  video.addEventListener("play", () => {
    send({ type: "courtside:parallel-interact" });
    updateControls();
  });
  ["pause", "ended", "timeupdate", "loadedmetadata", "emptied"].forEach((event) => video.addEventListener(event, updateControls));
  video.addEventListener("error", () => {
    failed = true;
    error.hidden = false;
    updateControls();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) video.pause();
  });
  window.addEventListener("pagehide", () => video.pause());
  selectClip(current);

  if (embedded) {
    const main = document.querySelector("main");
    const measure = () => send({ type: "courtside:parallel-size", height: Math.ceil(main.getBoundingClientRect().height) + 2 });
    new ResizeObserver(measure).observe(main);
    window.addEventListener("message", (event) => {
      if (event.origin !== location.origin || event.source !== window.parent) return;
      if (event.data?.type === "courtside:parallel-measure") measure();
      if (event.data?.type === "courtside:parallel-pause") video.pause();
    });
    measure();
  }
})();
