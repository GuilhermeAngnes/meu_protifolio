/* Utilitários compartilhados pelos painéis (Chart.js 4) */
(function () {
  // Tema atual (escuro por padrão). As cores mudam por tema; a ordem das séries nunca muda.
  const DARK = (document.documentElement.dataset.theme || 'dark') !== 'light';
  // Paleta categórica em ordem fixa (validada para daltonismo nos pares adjacentes), com passos por tema
  const SERIES = DARK
    ? ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263']
    : ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
  // rampa sequencial clara → escura (para barras ordinais)
  const SEQ = ['#cce3fd', '#b6d5f8', '#9dc8f7', '#84b9f3', '#6aabf1', '#519ced', '#338ced', '#257de0', '#2370cd', '#1b64be', '#1757ac', '#0f4a96', '#0e3d7e'];
  // mapa de calor: o valor baixo se aproxima da superfície (claro no tema claro, escuro no tema escuro)
  const HEAT = DARK ? [...SEQ].reverse() : SEQ;
  const heatInk = (i) => (DARK ? (i >= 7 ? '#0b0b0b' : '#ffffff') : (i >= 7 ? '#ffffff' : '#0b0b0b'));
  const DIV = DARK ? { pos: '#338ced', neg: '#eb6263', mid: '#383838' } : { pos: '#257de0', neg: '#ec4647', mid: '#efefef' };
  const T = DARK
    ? { ink: '#eef1f8', ink2: '#a9b2c8', grid: '#273250', zero: '#6b7695', surface: '#151d33', muted: '#1f4f8a', neg: '#eb6263',
        mov: ['#519ced', '#1757ac', '#f4a3a3', '#eb6263'], funil: [SEQ[3], SEQ[5], SEQ[7], SEQ[9], SEQ[11]] }
    : { ink: '#191919', ink2: '#666666', grid: '#e7e7e7', zero: '#999999', surface: '#ffffff', muted: '#9dc8f7', neg: '#ec4647',
        mov: ['#1b64be', '#84b9f3', '#f4a3a3', '#c62f30'], funil: [SEQ[12], SEQ[10], SEQ[8], SEQ[6], SEQ[3]] };
  const INK = { primary: T.ink, secondary: T.ink2, grid: T.grid };

  const nf = new Intl.NumberFormat('pt-BR');
  const nf1 = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const brl = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 });
  const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];

  const fmt = {
    int: (v) => nf.format(Math.round(v)),
    pct: (v) => nf1.format(v) + '%',
    signedPct: (v) => (v > 0 ? '+' : '') + nf1.format(v) + '%',
    brl: (v) => brl.format(v),
    brlK: (v) => {
      const a = Math.abs(v);
      if (a >= 1e6) return 'R$ ' + nf1.format(v / 1e6) + ' mi';
      if (a >= 1e3) return 'R$ ' + nf.format(Math.round(v / 1e3)) + ' mil';
      return brl.format(v);
    },
    mes: (ym) => { const [y, m] = ym.split('-'); return MESES[+m - 1] + '/' + y.slice(2); },
    mesNome: (m) => MESES[m - 1],
  };

  if (window.Chart) {
    Chart.defaults.font.family = getComputedStyle(document.documentElement).fontFamily;
    Chart.defaults.font.size = 12;
    Chart.defaults.locale = 'pt-BR';
    Chart.defaults.color = INK.secondary;
    Chart.defaults.borderColor = INK.grid;
    Chart.defaults.maintainAspectRatio = false;
    Chart.defaults.animation.duration = 400;
    Chart.defaults.plugins.legend.position = 'top';
    Chart.defaults.plugins.legend.align = 'start';
    Chart.defaults.plugins.legend.labels.boxWidth = 10;
    Chart.defaults.plugins.legend.labels.boxHeight = 10;
    Chart.defaults.plugins.legend.labels.useBorderRadius = true;
    Chart.defaults.plugins.legend.labels.borderRadius = 2;
    Chart.defaults.plugins.tooltip.backgroundColor = DARK ? '#000000' : '#191919';
    Chart.defaults.plugins.tooltip.padding = 10;
    Chart.defaults.plugins.tooltip.cornerRadius = 6;
    Chart.defaults.plugins.tooltip.boxPadding = 4;
    Chart.defaults.plugins.tooltip.usePointStyle = true;
    Chart.defaults.elements.line.borderWidth = 2;
    Chart.defaults.elements.point.radius = 0;
    Chart.defaults.elements.point.hoverRadius = 5;
    Chart.defaults.elements.point.hitRadius = 12;
    Chart.defaults.elements.bar.borderRadius = 4;
    Chart.defaults.scale.grid.drawTicks = false;
    Chart.defaults.scale.border = { display: false };
    Chart.defaults.scale.ticks.padding = 6;
    Chart.defaults.interaction = { mode: 'index', intersect: false };
  }

  /** Alterna entre gráfico e tabela de dados (acessibilidade). */
  function tableToggle(card, getChart, valueFmt) {
    const btn = card.querySelector('.tbl-btn');
    const box = card.querySelector('.chart-box');
    if (!btn || !box) return;
    let wrap = null;
    btn.addEventListener('click', () => {
      const showing = btn.getAttribute('aria-pressed') === 'true';
      if (showing) {
        wrap.remove(); wrap = null; box.hidden = false;
        btn.textContent = 'Ver tabela'; btn.setAttribute('aria-pressed', 'false');
        return;
      }
      const ch = getChart();
      const ds = ch.data.datasets.filter((d) => !d.hiddenInTable);
      let html = '<table class="data-table"><thead><tr><th></th>' +
        ds.map((d) => `<th>${d.label}</th>`).join('') + '</tr></thead><tbody>';
      ch.data.labels.forEach((lab, i) => {
        html += `<tr><td>${Array.isArray(lab) ? lab.join(' ') : lab}</td>` +
          ds.map((d) => { const v = d.data[i]; return `<td>${v == null ? '—' : (d.fmt || valueFmt || fmt.int)(typeof v === 'object' ? v.y : v)}</td>`; }).join('') + '</tr>';
      });
      html += '</tbody></table>';
      wrap = document.createElement('div');
      wrap.className = 'table-wrap';
      wrap.innerHTML = html;
      box.hidden = true;
      box.after(wrap);
      btn.textContent = 'Ver gráfico'; btn.setAttribute('aria-pressed', 'true');
    });
  }

  /** delta > 0 = melhora (verde). arrow: 'up'/'down' força a seta quando a direção difere da avaliação. */
  function setKpi(id, value, delta, deltaText, arrow) {
    const el = document.getElementById(id);
    if (!el) return;
    el.querySelector('.value').textContent = value;
    const d = el.querySelector('.delta');
    if (d) {
      d.className = 'delta ' + (delta > 0.05 ? 'up' : delta < -0.05 ? 'down' : 'flat');
      const seta = arrow ? (arrow === 'up' ? '▲ ' : '▼ ') : delta === 0 ? '' : (delta > 0.05 ? '▲ ' : delta < -0.05 ? '▼ ' : '● ');
      d.textContent = seta + deltaText;
    }
  }

  function segmented(el, onChange) {
    el.addEventListener('click', (e) => {
      const b = e.target.closest('button');
      if (!b) return;
      el.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      onChange(b.dataset.value);
    });
  }

  window.Painel = { SERIES, SEQ, HEAT, heatInk, DIV, INK, T, DARK, fmt, MESES, tableToggle, setKpi, segmented };
})();

// Menu mobile (compartilhado)
document.addEventListener('click', (e) => {
  const btn = e.target.closest('.menu-btn');
  if (btn) document.querySelector('.nav ul').classList.toggle('open');
});
