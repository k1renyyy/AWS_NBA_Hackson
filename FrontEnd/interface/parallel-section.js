// Keep the existing replay in place while the embedded exploration owns its UI.
(() => {
  const frame = document.querySelector('[data-parallel-frame]');
  const video = document.querySelector('[data-video]');
  if (!frame) return;
  const send = (type) => frame.contentWindow?.postMessage({ type }, location.origin);
  window.addEventListener('message', (event) => {
    if (event.origin !== location.origin || event.source !== frame.contentWindow) return;
    if (event.data?.type === 'courtside:parallel-interact') video?.pause();
  });
  video?.addEventListener('play', () => send('courtside:parallel-pause'));
  document.querySelector('.parallel-entry')?.addEventListener('click', () => video?.pause());
  document.querySelector('.parallel-return')?.addEventListener('click', () => send('courtside:parallel-pause'));
  // The player panel uses pushState, which does not emit hashchange.
  document.querySelector('.player-details-link')?.addEventListener('click', (event) => {
    if (event.defaultPrevented) send('courtside:parallel-pause');
  });
  const pauseForPlayerPanel = () => {
    if (location.hash === '#players') send('courtside:parallel-pause');
  };
  window.addEventListener('hashchange', pauseForPlayerPanel);
  window.addEventListener('popstate', pauseForPlayerPanel);
})();
