import {icon} from './icons.js';

const accents = [
  ['indigo', 'Índigo', '#5145cd'], ['blue', 'Azul', '#245dba'],
  ['teal', 'Jade', '#146e62'], ['rose', 'Rosa', '#a43761'],
  ['amber', 'Ámbar', '#8c5a12'], ['graphite', 'Grafito', '#394353'],
];
const groups = {
  theme: [['light', 'Claro'], ['dark', 'Oscuro'], ['system', 'Sistema']],
  font: [['sans', 'Inter'], ['humanist', 'Manrope'], ['mono', 'Mono']],
};
const segmented = (name, value) => `<div class="segmented">${groups[name].map(([id, label]) =>
  `<button type="button" data-preference="${name}" data-value="${id}" aria-pressed="${value === id}">${label}</button>`).join('')}</div>`;

export function appearanceCard() {
  const preferences = window.PlannerAppearance.get();
  return `<section class="card appearance-card" aria-labelledby="appearance-title">
    <div class="cardhead"><div><h2 id="appearance-title">Apariencia</h2><p class="muted">Elige cómo se siente tu espacio.</p></div><span class="pill">Guardado en este dispositivo</span></div>
    <div class="appearance-layout">
      <div class="appearance-controls">
        <fieldset><legend>Tema</legend>${segmented('theme', preferences.theme)}</fieldset>
        <fieldset><legend>Color de acento · <span id="accent-name" role="status">${accents.find(a => a[0] === preferences.accent)[1]}</span></legend>
          <div class="swatches">${accents.map(([id, label, color]) => `<button type="button" class="swatch" data-preference="accent" data-value="${id}" aria-label="${label}" title="${label}" aria-pressed="${preferences.accent === id}" style="--swatch:${color}"><span>${icon('check')}</span></button>`).join('')}</div>
        </fieldset>
        <fieldset><legend>Tipografía</legend>${segmented('font', preferences.font)}</fieldset>
      </div>
      <div class="appearance-preview" aria-label="Vista previa de la apariencia">
        <div class="eyebrow">Menos ruido. Más claridad.</div>
        <div class="preview-title">Espacio para lo importante.</div>
        <p class="preview-note">Tu agenda, tus ideas y tu siguiente paso.</p>
        <div class="preview-task"><span class="preview-check">${icon('check')}</span><span>Un pequeño avance, cada día.</span></div>
        <p class="preview-note">Los cambios se aplican al instante.</p>
      </div>
    </div>
  </section>`;
}

function syncControls() {
  const preferences = window.PlannerAppearance.get();
  document.querySelectorAll('[data-preference]').forEach(button =>
    button.setAttribute('aria-pressed', String(preferences[button.dataset.preference] === button.dataset.value)));
  const label = document.querySelector('#accent-name');
  if (label) label.textContent = accents.find(a => a[0] === preferences.accent)[1];
}

export function wireAppearance() {
  const card = document.querySelector('.appearance-card');
  if (!card) return;
  card.addEventListener('click', event => {
    const button = event.target.closest('[data-preference]');
    if (button) window.PlannerAppearance.set({[button.dataset.preference]: button.dataset.value});
  });
  syncControls();
}
window.addEventListener('planner-appearance-change', syncControls);
