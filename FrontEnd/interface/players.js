// Keep one video element alive in the parent while the roster is displayed.
if (window.parent === window) {
  window.location.replace('./index.html#players');
}
document.querySelector('[data-back-to-video]').addEventListener('click', event => {
  if (window.parent !== window) {
    event.preventDefault();
    window.parent.postMessage({ type: 'courtside:back-to-video' }, window.location.origin);
  }
});

const rosterRoot = document.querySelector('[data-rosters]');
const rosterStatus = document.querySelector('[data-roster-status]');
const positions = { G: '后卫', F: '前锋', C: '中锋', 'G-F': '后卫 / 前锋', 'F-C': '前锋 / 中锋' };
const teams = { DAL: { city: 'DALLAS', name: '独行侠', logo: 'mavericks' }, HOU: { city: 'HOUSTON', name: '火箭', logo: 'rockets' } };
const escapeHTML = value => String(value).replace(/[&<>"']/g, char => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[char]));
const rawValue = metric => metric.value === null ? '暂无数据' : metric.value.toFixed(metric.unit === '影响力值' ? 2 : 1);

function radar(player) {
  const point = (i, radius) => {
    const angle = -Math.PI / 2 + i * Math.PI / 3;
    return [150 + Math.cos(angle) * radius, 142 + Math.sin(angle) * radius];
  };
  const polygon = radius => Array.from({length:6}, (_, i) => point(i, radius).join(',')).join(' ');
  const grid = [25, 50, 75, 100].map(level => `<polygon class="radar-gridline" points="${polygon(level * .9)}" />`).join('');
  const spokes = player.metrics.map((m, i) => {
    const [x,y] = point(i,90), [lx,ly] = point(i,119);
    return `<line class="radar-gridline" x1="150" y1="142" x2="${x}" y2="${y}" /><text x="${lx}" y="${ly}" text-anchor="middle" dominant-baseline="middle">${escapeHTML(m.label)}</text>`;
  }).join('');
  const available = player.metrics.every(m => m.percentile !== null);
  const shape = available ? `<polygon class="radar-shape" points="${player.metrics.map((m,i) => point(i,m.percentile*.9).join(',')).join(' ')}" />` : '';
  const dots = player.metrics.map((m,i) => {
    if (m.percentile === null) return '';
    const [x,y] = point(i,m.percentile*.9);
    return `<circle class="radar-dot" cx="${x}" cy="${y}" r="3"><title>${escapeHTML(m.label)}：${m.percentile} 百分位；原始值 ${rawValue(m)}</title></circle>`;
  }).join('');
  return `<svg class="radar" viewBox="0 0 300 282" role="img" aria-labelledby="radar-title-${player.id}"><title id="radar-title-${player.id}">${escapeHTML(player.name)}的六维表现：${player.metrics.map(m=>`${m.label} ${m.percentile ?? '缺失'} 百分位`).join('，')}</title>${grid}${spokes}<text class="radar-scale" x="155" y="98">50</text><text class="radar-scale" x="155" y="53">100</text>${shape}${dots}</svg>`;
}
function playerCard(player) {
  const article = document.createElement('article');
  article.className = 'roster-card';
  const id = `details-${player.id}`;
  const fallback = './assets/player-placeholder.svg';
  let avatar = fallback;
  if (/^\.\/assets\/players\/\d+\.png$/.test(player.avatar)) avatar = player.avatar;
  article.innerHTML = `<h3 class="roster-card__heading"><button class="roster-card__toggle" type="button" aria-expanded="false" aria-controls="${id}">
    <span class="roster-portrait"><img src="${escapeHTML(avatar)}" alt="${escapeHTML(player.name)}头像" loading="lazy" /></span>
    <span class="roster-identity"><strong>${escapeHTML(player.name)}</strong><small>${escapeHTML(positions[player.position] ?? '位置待补充')} <span>/ ${escapeHTML(player.position)}</span></small></span><span class="expand-mark" aria-hidden="true">＋</span></button></h3>
    <div class="roster-card__details" id="${id}" hidden><div class="roster-detail-inner">
      <div class="player-summary"><span><b>${player.games}</b> 出场</span><span><b>${player.minutes.toFixed(1)}</b> 分钟 / 场</span><span>2025–26</span></div>
      <div class="radar-layout"><figure><figcaption>六维表现 <span>数据集内百分位</span></figcaption>${radar(player)}</figure>
      <dl class="metric-list">${player.metrics.map(m=>`<div><dt>${escapeHTML(m.label)}<small>${escapeHTML(m.unit)}</small></dt><dd>${rawValue(m)}<small>${m.percentile === null ? '暂无数据' : `P${m.percentile.toFixed(1)}`}</small></dd></div>`).join('')}</dl></div>
      <div class="extra-stats"><div><span>球员引力</span><strong>${player.gravity?.toFixed(2) ?? '暂无数据'}</strong></div><div><span>投篮命中率</span><strong>${player.fg === null ? '暂无数据' : `${(player.fg*100).toFixed(1)}%`}</strong></div><div><span>高于预期命中率</span><strong>${player.aboveExpected === null ? '暂无数据' : `${player.aboveExpected>0?'+':''}${(player.aboveExpected*100).toFixed(1)} pp`}</strong></div></div>
      <p class="card-data-note">P = 在 ${player.metrics[0].sample} 名球员中的百分位 · 同分取中位排名</p>
    </div></div>`;
  article.querySelector('img').addEventListener('error', event => { event.target.src = fallback; }, { once:true });
  return article;
}

function wireRoster(section) {
  let locked = null;
  let hovered = null;
  let focused = null;
  const cards = [...section.querySelectorAll('.roster-card')];
  const finePointer = matchMedia('(hover: hover) and (pointer: fine)');
  const render = () => {
    const selected = hovered ?? focused ?? locked;
    cards.forEach(card => {
      const open = card === selected;
      card.classList.toggle('is-expanded', open);
      card.classList.toggle('is-locked', card === locked);
      card.querySelector('button').setAttribute('aria-expanded', String(open));
      card.querySelector('.roster-card__details').hidden = !open;
      card.querySelector('.expand-mark').textContent = card === locked ? '−' : open ? '↗' : '＋';
    });
  };
  cards.forEach(card => {
    card.addEventListener('pointerenter', event => { if (finePointer.matches && event.pointerType !== 'touch') { hovered = card; render(); } });
    card.addEventListener('pointerleave', () => { hovered = null; render(); });
    card.addEventListener('focusin', () => { focused = card; render(); });
    card.addEventListener('focusout', event => { if (!card.contains(event.relatedTarget)) { focused = null; render(); } });
    card.querySelector('button').addEventListener('click', () => {
      locked = locked === card ? null : card;
      hovered = null; focused = null; render();
    });
    card.addEventListener('keydown', event => {
      if (event.key === 'Escape') { locked = null; hovered = null; focused = null; render(); }
    });
  });
}
async function loadPlayers() {
  try {
    const response = await fetch('./data/players.json');
    if (!response.ok) throw new Error('球员数据请求失败');
    const data = await response.json();
    for (const [code, team] of Object.entries(teams)) {
      const players = data.players.filter(p=>p.team===code);
      const section = document.createElement('section');
      section.className = `team-roster team-roster--${code.toLowerCase()}`;
      section.setAttribute('aria-label', `${team.name}球员`);
      section.innerHTML = `<header class="roster-team-heading"><div><span>${team.city}</span><h2>${team.name}</h2></div><span>${String(players.length).padStart(2,'0')} PLAYERS</span></header><div class="roster-list"></div>`;
      players.forEach(player => section.querySelector('.roster-list').append(playerCard(player)));
      rosterRoot.append(section);
      wireRoster(section);
    }
    rosterStatus.hidden = true;
  } catch (error) {
    rosterStatus.textContent = '暂时无法加载球员数据，请刷新重试。请通过本地预览服务打开此页面。';
  }
}
loadPlayers();
