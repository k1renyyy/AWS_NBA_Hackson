const player = document.querySelector("[data-media-player]");
const video = player?.querySelector("[data-video]");
const progress = document.querySelector("[data-progress]");
const time = player?.querySelector("[data-time]");
const subtitle = player?.querySelector("[data-subtitle]");
const carousel = document.querySelector("[data-carousel]");
const carouselTrack = carousel?.querySelector("[data-carousel-track]");
const carouselSlides = [...(carousel?.querySelectorAll("[data-carousel-slide]") ?? [])];
const carouselDots = [...(carousel?.querySelectorAll("[data-carousel-dot]") ?? [])];
const carouselCurrent = carousel?.querySelector("[data-carousel-current]");

let carouselIndex = 0;
let carouselTimer;
let dragStartX = null;
let dragDeltaX = 0;

const icons = {
  play: '<path d="m8 5 11 7-11 7Z" />',
  pause: '<path d="M8 5h3v14H8zM14 5h3v14h-3z" />',
  volume:
    '<path d="M4 10v4h4l5 4V6L8 10H4Z" /><path d="M16 9c1.8 1.6 1.8 4.4 0 6M18.5 6.5c3.4 3 3.4 8 0 11" />',
  muted:
    '<path d="M4 10v4h4l5 4V6L8 10H4Z" /><path d="m17 10 4 4M21 10l-4 4" />',
};

function formatTime(value) {
  if (!Number.isFinite(value)) return "00:00";
  const minutes = Math.floor(value / 60);
  const seconds = Math.floor(value % 60);
  return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
}

function updatePlayState() {
  if (!video || !player) return;
  const isPlaying = !video.paused && !video.ended;
  player.classList.toggle("is-playing", isPlaying);

  player.querySelectorAll('[data-action="toggle"]').forEach((button) => {
    const icon = button.querySelector("svg");
    button.setAttribute("aria-label", isPlaying ? "暂停视频" : "播放视频");
    if (icon) icon.innerHTML = isPlaying ? icons.pause : icons.play;
  });


}

function updateTimeline() {
  if (!video || !progress || !time) return;
  const duration = Number.isFinite(video.duration) ? video.duration : (highlightData?.video.duration_ms ?? 0) / 1000;
  const percentage = duration ? (video.currentTime / duration) * 100 : 0;
  progress.value = String(percentage);
  progress.style.setProperty("--progress", `${percentage}%`);
  time.textContent = `${formatTime(video.currentTime)} / ${formatTime(duration)}`;
  progress.setAttribute("aria-valuetext", `${formatTime(video.currentTime)} / ${formatTime(duration)}`);
  updateGameState(video.currentTime, duration);
}

function toggleVideo() {
  if (!video) return;
  if (video.paused || video.ended) {
    video.play().catch(() => {
      if (subtitle) { subtitle.classList.remove("sr-only"); subtitle.textContent = "视频暂不可用，请检查视频地址后重试。"; }
    });
  } else {
    video.pause();
  }
}

function showPoster(nextIndex, restart = true) {
  if (!carouselTrack || !carouselSlides.length) return;
  carouselIndex = (nextIndex + carouselSlides.length) % carouselSlides.length;
  carouselTrack.style.transform = `translateX(-${carouselIndex * 100}%)`;

  carouselSlides.forEach((slide, index) => {
    slide.setAttribute("aria-hidden", String(index !== carouselIndex));
  });

  carouselDots.forEach((dot, index) => {
    const isCurrent = index === carouselIndex;
    dot.classList.toggle("is-active", isCurrent);
    if (isCurrent) dot.setAttribute("aria-current", "true");
    else dot.removeAttribute("aria-current");
  });

  if (carouselCurrent) {
    carouselCurrent.textContent = String(carouselIndex + 1).padStart(2, "0");
  }

  if (restart) schedulePosterAdvance();
}

function schedulePosterAdvance() {
  window.clearTimeout(carouselTimer);
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  carouselTimer = window.setTimeout(() => showPoster(carouselIndex + 1), 5500);
}

carousel?.querySelector("[data-carousel-previous]")?.addEventListener("click", () => {
  showPoster(carouselIndex - 1);
});

carousel?.querySelector("[data-carousel-next]")?.addEventListener("click", () => {
  showPoster(carouselIndex + 1);
});

carouselDots.forEach((dot, index) => {
  dot.addEventListener("click", () => showPoster(index));
});

carousel?.addEventListener("keydown", (event) => {
  if (event.key === "ArrowLeft") showPoster(carouselIndex - 1);
  if (event.key === "ArrowRight") showPoster(carouselIndex + 1);
});

carousel?.addEventListener("pointerdown", (event) => {
  if (event.target.closest("button")) return;
  dragStartX = event.clientX;
  dragDeltaX = 0;
  carousel.classList.add("is-dragging");
  carousel.setPointerCapture?.(event.pointerId);
  window.clearTimeout(carouselTimer);
});

carousel?.addEventListener("pointermove", (event) => {
  if (dragStartX === null || !carouselTrack) return;
  dragDeltaX = event.clientX - dragStartX;
  carouselTrack.style.transform = `translateX(calc(-${carouselIndex * 100}% + ${dragDeltaX}px))`;
});

function finishPosterDrag() {
  if (dragStartX === null) return;
  carousel?.classList.remove("is-dragging");
  if (Math.abs(dragDeltaX) > 52) {
    showPoster(carouselIndex + (dragDeltaX < 0 ? 1 : -1));
  } else {
    showPoster(carouselIndex);
  }
  dragStartX = null;
  dragDeltaX = 0;
}

carousel?.addEventListener("pointerup", finishPosterDrag);
carousel?.addEventListener("pointercancel", finishPosterDrag);
carousel?.addEventListener("mouseenter", () => window.clearTimeout(carouselTimer));
carousel?.addEventListener("mouseleave", schedulePosterAdvance);
carousel?.addEventListener("focusin", () => window.clearTimeout(carouselTimer));
carousel?.addEventListener("focusout", schedulePosterAdvance);

player?.addEventListener("click", (event) => {
  const button = event.target.closest("[data-action]");
  if (!button || !video) return;

  const action = button.dataset.action;
  if (action === "toggle") toggleVideo();

  if (action === "mute") {
    video.muted = !video.muted;
    const icon = button.querySelector("svg");
    button.setAttribute("aria-label", video.muted ? "取消静音" : "静音");
    if (icon) icon.innerHTML = video.muted ? icons.muted : icons.volume;
  }

  if (action === "fullscreen") {
    const target = player.querySelector(".media-player__viewport");
    if (document.fullscreenElement) {
      document.exitFullscreen?.();
    } else {
      target?.requestFullscreen?.();
    }
  }
});

progress?.addEventListener("input", () => {
  if (!video || !Number.isFinite(video.duration)) return;
  video.currentTime = (Number(progress.value) / 100) * video.duration;
  updateTimeline();
});

video?.addEventListener("play", updatePlayState);
video?.addEventListener("pause", updatePlayState);
video?.addEventListener("ended", updatePlayState);
video?.addEventListener("timeupdate", updateTimeline);
video?.addEventListener("loadedmetadata", updateTimeline);

document.querySelectorAll("[data-scroll-to]").forEach((button) => {
  button.addEventListener("click", () => {
    document.getElementById(button.dataset.scrollTo)?.scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" });
  });
});

// Original-source timestamps differ from the narrated delivery timeline.
let highlightData = null;
let moments = [];
let courtMoments = [];
let roster = [];
let dots = [];
let activeMoment = -1;
const pins = document.querySelector("[data-moment-pins]");
const markers = document.querySelector("[data-moment-markers]");
const feed = document.querySelector("[data-event-feed]");
const currentPlay = document.querySelector("[data-current-play]");
const courtPlayers = document.querySelector("[data-court-players]");
const avatarIds = { A1: 1630314, A2: 203939, A3: 1631108, A4: 1642843, A5: 1629023,
  D1: 1629006, D2: 1641708, D3: 203991, D4: 1631095, D5: 201142 };
const eventSymbols = { ball: "●", pass: "⇢", screen: "⊥", cut: "↗", defend: "◇", shot: "◎", recover: "↻", fall: "↓", score: "+3" };
const eventIcons = { screen_setup: "screen", pass_intent: "pass", pass_received: "pass",
  contested_finish: "shot", possession_recovered: "recover", possession_reorganized: "ball",
  screen_and_pressure: "cut", shot_preparation: "shot", contested_three: "shot",
  after_shot_contact: "fall", score_confirmed: "score" };
const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const portrait = id => `./assets/players/${avatarIds[id]}.png`;
function imageFallback(image) {
  image.addEventListener("error", () => { image.src = "./assets/player-placeholder.svg"; }, { once: true });
}

// Court terms give a schematic half-court position, rather than a camera projection.
function courtPosition(person, index) {
  const text = person?.court_position ?? "";
  if (!text || /未知|之外/.test(text)) return null;
  let x = 73, y = text.includes("远侧") ? 29 : text.includes("近侧") ? 72 : 46;
  if (/底角/.test(text)) x = 89;
  else if (/篮下|篮筐|限制区/.test(text)) x = 88;
  else if (/禁区/.test(text)) x = /外沿|边缘/.test(text) ? 76 : 83;
  else if (/弧顶|高位|左侧外线|左侧弧线/.test(text)) x = 55;
  else if (/三分|外线|右翼|左翼|外围/.test(text)) x = 65;
  else if (/罚球/.test(text)) x = 71;
  if (/左翼/.test(text)) y = 28;
  if (/右底角/.test(text)) y = 84;
  if (/边线外|地面/.test(text)) { x = 63; y = 89; }
  // Small stable offsets keep opposing jerseys readable in the same area.
  x += index >= 5 ? 2 : -2;
  y += (index % 5 - 2) * 2;
  return [Math.max(7, Math.min(94, x)), Math.max(9, Math.min(91, y))];
}

function positionsForFrame(frame) {
  const positions = roster.map((person, index) => courtPosition(frame.players.find(p => p.id === person.id), index));
  // Relative descriptions are schematic offsets around the same-frame anchor.
  roster.forEach((person, index) => {
    const description = frame.players.find(p => p.id === person.id)?.court_position ?? "";
    const relation = description.match(/^([AD][1-5])(前方|右后侧|右侧|身后|身旁)/);
    if (!relation) return;
    const anchor = positions[roster.findIndex(p => p.id === relation[1])];
    const offset = relation[2] === "前方" ? [5, 0] : /后/.test(relation[2]) ? [-4, 4] : [0, 5];
    positions[index] = anchor ? [Math.min(94, Math.max(7, anchor[0] + offset[0])), Math.min(91, Math.max(9, anchor[1] + offset[1]))] : null;
  });
  return positions;
}

function sourceTimeAt(seconds) {
  const milliseconds = seconds * 1000;
  const segment = highlightData.video.segments.find(s => milliseconds >= s.output_start_ms && milliseconds < s.output_end_ms);
  if (!segment) return highlightData.video.segments.at(-1)?.source_end_ms / 1000 || seconds;
  if (segment.type === "freeze") return segment.source_start_ms / 1000;
  const fraction = (milliseconds - segment.output_start_ms) / (segment.output_end_ms - segment.output_start_ms);
  return (segment.source_start_ms + fraction * (segment.source_end_ms - segment.source_start_ms)) / 1000;
}

function seekToMoment(moment) {
  if (!Number.isFinite(video?.duration)) return;
  video.currentTime = Math.max(0, Math.min(video.duration, moment.seconds));
  updateTimeline();
}

function replayMoment(moment) {
  seekToMoment(moment);
  video.play().catch(() => {
    if (subtitle) { subtitle.classList.remove("sr-only"); subtitle.textContent = "请点击播放按钮继续观看。"; }
  });
  player.querySelector(".media-player__viewport").scrollIntoView({ block: "nearest", behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" });
}

function renderHighlights(data) {
  highlightData = data;
  roster = data.roster;
  moments = data.keyframes.map(frame => {
    const actor = roster.find(person => person.id === frame.event.primary_actor_id);
    const positions = positionsForFrame(frame);
    const iconId = eventIcons[frame.event.type] ?? "ball";
    return { frame, actor, positions, seconds: frame.output_time_ms / 1000,
      start: frame.output_start_ms / 1000, end: frame.output_end_ms / 1000,
      iconId, style: data.event_style_registry[iconId], team: actor.id.startsWith("A") ? "dal" : "hou" };
  });
  courtMoments = (data.court_keyframes ?? []).map(frame => ({ frame, positions: positionsForFrame(frame), seconds: frame.source_ms / 1000 }));
  pins.replaceChildren(); markers.replaceChildren(); feed.replaceChildren(); courtPlayers.replaceChildren();
  roster.forEach((person, index) => {
    const dot = document.createElement("button");
    dot.type = "button";
    dot.className = `court-player ${person.id.startsWith("A") ? "dal" : "hou"}`;
    dot.dataset.playerId = person.id;
    dot.setAttribute("aria-label", `${person.name} · #${person.jersey} · 大致站位`);
    dot.setAttribute("aria-describedby", `court-profile-${person.id}`);
    dot.innerHTML = `<span class="court-player__number">${escapeHtml(person.jersey)}</span>
      <span class="court-player__effect" aria-hidden="true"></span>
      <span class="court-profile" id="court-profile-${person.id}" role="tooltip">
        <img src="${portrait(person.id)}" alt="${escapeHtml(person.name)}头像" />
        <strong>${escapeHtml(person.name)}</strong><small>${person.id.startsWith("A") ? "DAL" : "HOU"} · #${escapeHtml(person.jersey)}</small>
      </span>`;
    imageFallback(dot.querySelector("img"));
    courtPlayers.append(dot);
  });
  dots = [...courtPlayers.children];
  moments.forEach((moment, index) => {
    const pct = moment.seconds / (data.video.duration_ms / 1000) * 100;
    const chapter = moment.frame.chapter ?? { label: moment.style.label.split(" /")[0], title: moment.frame.title, summary: moment.frame.state.summary };
    const number = String(index + 1).padStart(2, "0");
    const marker = document.createElement("button");
    marker.type = "button";
    marker.className = "timeline-marker";
    marker.style.setProperty("--position", `${pct}%`);
    marker.style.setProperty("--event", moment.style.color);
    marker.textContent = number;
    marker.setAttribute("aria-label", `回看章节 ${number}，${formatTime(moment.seconds)}，${chapter.title}`);
    marker.addEventListener("click", () => replayMoment(moment));
    markers.append(marker);
    const pin = document.createElement("button");
    pin.type = "button";
    pin.className = `moment-card ${moment.team}`;
    pin.style.setProperty("--event", moment.style.color);
    pin.setAttribute("aria-label", `回看 ${formatTime(moment.seconds)}，${chapter.title}`);
    pin.setAttribute("aria-describedby", `chapter-description-${index}`);
    pin.innerHTML = `<span class="moment-card__meta"><span>${number} · ${escapeHtml(chapter.label)}</span><time>${formatTime(moment.seconds)}</time></span>
      <span class="moment-card__player"><img src="${portrait(moment.actor.id)}" alt="" /><span>${escapeHtml(moment.actor.name)}</span></span>
      <strong class="moment-card__title">${escapeHtml(chapter.title)}</strong>
      <span class="moment-card__summary" id="chapter-description-${index}">${escapeHtml(chapter.summary)}</span>
      <span class="moment-card__footer"><span data-chapter-state>点击回看</span><span aria-hidden="true">↗</span></span>`;
    imageFallback(pin.querySelector("img"));
    pin.addEventListener("click", () => replayMoment(moment));
    pins.append(pin);
    const row = document.createElement("button");
    row.type = "button"; row.className = `feed-event ${moment.team}`;
    row.setAttribute("aria-label", `回看 ${formatTime(moment.seconds)}，${moment.frame.title}`);
    row.innerHTML = `<time>${formatTime(moment.seconds)}</time><i aria-hidden="true" style="background:${moment.style.color}"></i><span><strong>${escapeHtml(moment.frame.title)}</strong><small>${escapeHtml(moment.actor.name)} · ${escapeHtml(moment.frame.state.summary)}</small></span><span aria-hidden="true">↗</span>`;
    row.addEventListener("click", () => seekToMoment(moment)); feed.append(row);
  });
  const bands = document.querySelector("[data-slow-segments]");
  bands.replaceChildren();
  const analysisSegments = data.video.segments.filter(segment => ["slow_motion", "freeze"].includes(segment.type));
  analysisSegments.forEach(segment => {
    const band = document.createElement("span");
    band.className = "slow-motion-segment";
    band.style.left = `${segment.output_start_ms / data.video.duration_ms * 100}%`;
    band.style.width = `${(segment.output_end_ms - segment.output_start_ms) / data.video.duration_ms * 100}%`;
    band.title = `${formatTime(segment.output_start_ms / 1000)}–${formatTime(segment.output_end_ms / 1000)} · ${segment.type === "freeze" ? "定格解说" : "0.25× 慢放"}`;
    bands.append(band);
  });
  const hasFreezes = analysisSegments.some(segment => segment.type === "freeze");
  document.querySelector("[data-analysis-key]").textContent = hasFreezes ? "红色段落 · 定格解说" : "红色段落 · 0.25× 慢放";
  bands.setAttribute("aria-label", hasFreezes ? "红色代表定格解说区间" : "红色代表慢放区间");
  document.querySelector("[data-moment-count]").textContent = `${moments.length} 个关键时刻`;
  document.querySelector("[data-feed-footer]").textContent = `${moments.length} 个关键时刻 · 点击播报回看`;
  document.querySelector(".play-timeline").classList.toggle("has-four-moments", moments.length <= 4);
  activeMoment = null;
  updateTimeline();
}

function updateGameState(seconds, duration) {
  document.querySelector("[data-duration]").textContent = formatTime(duration);
  document.querySelector("[data-court-time]").textContent = formatTime(seconds);
  if (!moments.length) return;
  const index = moments.findLastIndex(moment => seconds + .02 >= moment.seconds);
  const moment = moments[Math.max(0, index)];
  const next = moments[index + 1];
  let positions = moment.positions;
  let courtState = moment.frame.state;
  let courtAvailable = true;
  if (courtMoments.length) {
    const sourceSeconds = sourceTimeAt(seconds);
    const courtIndex = Math.max(0, courtMoments.findLastIndex(item => item.seconds <= sourceSeconds + .0001));
    const currentCourt = courtMoments[courtIndex];
    const nextCourt = courtMoments[courtIndex + 1];
    courtAvailable = currentCourt.frame.court_available !== false && sourceSeconds * 1000 <= (currentCourt.frame.valid_until_ms ?? Infinity);
    courtState = currentCourt.frame.state;
    const blend = nextCourt ? Math.max(0, Math.min(1, (sourceSeconds - currentCourt.seconds) / (nextCourt.seconds - currentCourt.seconds))) : 0;
    positions = currentCourt.positions.map((point, i) => point && nextCourt?.positions[i] ? point.map((value, axis) => value + (nextCourt.positions[i][axis] - value) * blend) : point);
  } else if (next) {
    const blend = Math.max(0, Math.min(1, (seconds - moment.seconds) / (next.seconds - moment.seconds)));
    positions = moment.positions.map((point, i) => point && next.positions[i] ? point.map((value, axis) => value + (next.positions[i][axis] - value) * blend) : point);
  }
  document.querySelector("[data-court-note]").hidden = courtAvailable;
  const effectIsCurrent = seconds >= moment.start && seconds <= moment.end;
  dots.forEach((dot, i) => {
    dot.hidden = !courtAvailable || !positions[i];
    if (dot.hidden) return;
    const id = roster[i].id;
    const focus = index >= 0 && moment.frame.event.actor_ids.includes(id);
    const marker = moment.frame.visualization.focus_markers.find(m => m.player_id === id);
    dot.style.left = `${positions[i][0]}%`; dot.style.top = `${positions[i][1]}%`;
    dot.classList.toggle("profile-right", positions[i][0] > 65);
    dot.classList.toggle("profile-below", positions[i][1] < 45);
    dot.classList.toggle("is-active", focus);
    dot.classList.toggle("is-shooting", effectIsCurrent && id === moment.frame.state.shooter_id);
    dot.classList.toggle("is-defending", effectIsCurrent && marker?.icon_id === "defend");
    const actorIndex = roster.findIndex(r => r.id === moment.actor.id);
    const opponent = positions[actorIndex] ?? positions[i];
    dot.style.setProperty("--defense-angle", `${Math.atan2((opponent[1] - positions[i][1]) * 280, (opponent[0] - positions[i][0]) * 500) * 180 / Math.PI}deg`);
  });
  const ballId = courtState.ball_handler_id;
  const ballIndex = roster.findIndex(r => r.id === ballId);
  const ball = document.querySelector("[data-ball]");
  ball.hidden = !courtAvailable || ballIndex < 0 || !positions[ballIndex];
  if (!ball.hidden) { ball.style.left = `${positions[ballIndex][0] + 3}%`; ball.style.top = `${positions[ballIndex][1] + 3}%`; }
  const outro = highlightData.outro;
  const isOutro = outro && seconds * 1000 >= outro.output_time_ms;
  const activeKey = isOutro ? "outro" : index;
  if (activeKey === activeMoment) return;
  activeMoment = activeKey;
  currentPlay.className = `current-play ${isOutro || index < 0 ? "dal" : moment.team}`;
  currentPlay.textContent = isOutro ? `${outro.title} · ${outro.summary}` : index < 0 ? "00:00 · 回合开始" : `${formatTime(moment.seconds)} · ${moment.actor.name} · ${moment.frame.title}`;
  [pins, markers, feed].forEach(container => [...container.children].forEach((item, i) => {
    item.classList.toggle("is-active", !isOutro && i === index);
    if (!isOutro && i === index) item.setAttribute("aria-current", "true");
    else item.removeAttribute("aria-current");
    const label = item.querySelector("[data-chapter-state]");
    if (label) label.textContent = !isOutro && i === index ? "当前片段 · 再看一次" : "点击回看";
  }));
  const row = feed.children[index];
  if (!row || isOutro) return;
  if (row.offsetTop < feed.scrollTop || row.offsetTop + row.offsetHeight > feed.scrollTop + feed.clientHeight) {
    feed.scrollTop = row.offsetTop - feed.clientHeight / 2 + row.offsetHeight / 2;
  }
}

fetch("./data/highlights.json", { cache: "no-store" })
  .then(response => { if (!response.ok) throw new Error("高光数据载入失败"); return response.json(); })
  .then(renderHighlights)
  .catch(() => {
    currentPlay.textContent = "高光信息暂不可用，请刷新页面重试。";
    document.querySelector("[data-moment-count]").textContent = "数据未载入";
  });
video?.addEventListener("click", toggleVideo);
video?.addEventListener("error", () => {
  subtitle?.classList.remove("sr-only");
  if (subtitle) subtitle.textContent = "视频暂不可用，请检查视频地址后重试。";
});
updatePlayState();
updateTimeline();
showPoster(0);

// Re-entering the hero restarts its rightward entrance, including back navigation.
const heroCopy = document.querySelector(".hero__copy");
if (heroCopy && "IntersectionObserver" in window) {
  const heroObserver = new IntersectionObserver(([entry]) => {
    if (entry.intersectionRatio >= .3) heroCopy.classList.add("is-in-view");
    else if (!entry.isIntersecting) heroCopy.classList.remove("is-in-view");
  }, { threshold: [0, .3] });
  heroObserver.observe(heroCopy);
  window.addEventListener("pageshow", () => {
    heroCopy.classList.remove("is-in-view");
    requestAnimationFrame(() => requestAnimationFrame(() => {
      const bounds = heroCopy.getBoundingClientRect();
      if (bounds.bottom > 0 && bounds.top < innerHeight) heroCopy.classList.add("is-in-view");
    }));
  });
}
