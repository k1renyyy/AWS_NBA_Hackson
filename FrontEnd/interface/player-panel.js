// Roster navigation stays in the same document so playback never reloads.
(() => {
  const link = document.querySelector('.player-details-link');
  const returnButton = document.querySelector('[data-return-to-video]');
  const story = document.querySelector('#story');
  let frame;
  let showing = false;
  let returnScroll = null;

  function renderView() {
    const open = location.hash === '#players';
    if (showing === open) return;
    showing = open;
    if (open) {
      returnScroll = history.state?.returnScroll ?? story.offsetTop;
      if (!frame) {
        frame = document.createElement('iframe');
        frame.className = 'player-panel-frame';
        frame.title = 'Player Details';
        frame.src = './players.html';
        document.body.append(frame);
      }
      frame.hidden = false;
      document.body.classList.add('is-viewing-players');
      frame.focus();
    } else {
      if (frame) frame.hidden = true;
      document.body.classList.remove('is-viewing-players');
      window.scrollTo({ top: returnScroll ?? story.offsetTop, behavior: 'instant' });
      link.focus({ preventScroll: true });
    }
  }

  function returnToVideo() {
    if (history.state?.courtsidePanel) history.back();
    else {
      history.replaceState(null, '', '#story');
      renderView();
    }
  }

  link.addEventListener('click', event => {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    history.pushState({ courtsidePanel: true, returnScroll: window.scrollY }, '', '#players');
    renderView();
  });
  returnButton.addEventListener('click', returnToVideo);
  window.addEventListener('message', event => {
    if (event.origin === location.origin && event.source === frame?.contentWindow && event.data?.type === 'courtside:back-to-video') returnToVideo();
  });
  window.addEventListener('popstate', renderView);
  window.addEventListener('hashchange', renderView);
  renderView();
})();
