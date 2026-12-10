/* Alternância de tema claro/escuro (escuro é o padrão). A escolha fica salva no navegador. */
(function () {
  function aplicar(t) {
    document.documentElement.dataset.theme = t;
    try { localStorage.setItem('tema', t); } catch (e) { /* navegação privada */ }
    document.querySelectorAll('.theme-btn').forEach((b) => b.setAttribute('aria-label', t === 'dark' ? 'Mudar para o tema claro' : 'Mudar para o tema escuro'));
  }
  document.addEventListener('click', (e) => {
    const b = e.target.closest('.theme-btn');
    if (!b) return;
    const novo = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light';
    aplicar(novo);
    // páginas com gráficos são redesenhadas com as cores do novo tema
    if (window.Chart) location.reload();
  });
  aplicar(document.documentElement.dataset.theme || 'dark');
})();
