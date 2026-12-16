/* Loaded before styles so a saved dark theme never flashes a light surface. */
(() => {
  const key = 'planner-appearance';
  const defaults = {theme: 'system', accent: 'indigo', font: 'sans'};
  const choices = {
    theme: ['system', 'light', 'dark'],
    accent: ['indigo', 'blue', 'teal', 'rose', 'amber', 'graphite'],
    font: ['sans', 'humanist', 'mono'],
  };
  const media = matchMedia('(prefers-color-scheme: dark)');
  function validate(value) {
    return Object.fromEntries(Object.entries(defaults).map(([name, fallback]) =>
      [name, choices[name].includes(value?.[name]) ? value[name] : fallback]));
  }
  function read() {
    try { return validate(JSON.parse(localStorage.getItem(key))); }
    catch { return {...defaults}; }
  }
  let preferences = read();
  function apply() {
    const dark = preferences.theme === 'dark' || (preferences.theme === 'system' && media.matches);
    const root = document.documentElement;
    root.dataset.theme = dark ? 'dark' : 'light';
    root.dataset.accent = preferences.accent;
    root.dataset.font = preferences.font;
    root.style.colorScheme = dark ? 'dark' : 'light';
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', dark ? '#151619' : '#f7f8fa');
  }
  window.PlannerAppearance = {
    get: () => ({...preferences}),
    set(value) {
      preferences = validate({...preferences, ...value});
      try { localStorage.setItem(key, JSON.stringify(preferences)); } catch { /* Still applies for this visit. */ }
      apply();
      window.dispatchEvent(new Event('planner-appearance-change'));
    },
  };
  media.addEventListener('change', apply);
  window.addEventListener('storage', event => {
    if (event.key === key || event.key === null) {
      preferences = read(); apply();
      window.dispatchEvent(new Event('planner-appearance-change'));
    }
  });
  apply();
})();
