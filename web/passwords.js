export const MIN_PASSWORD_LENGTH = 12;
export const SYMBOLS = '!@#$%^&*()_+-=[]{};\'\\:"|<>?,./`~';
export const passwordRules = value => [
  {label:'12 caracteres como mínimo',valid:value.length >= MIN_PASSWORD_LENGTH},
  {label:'Una letra mayúscula',valid:/[A-Z]/.test(value)},
  {label:'Una letra minúscula',valid:/[a-z]/.test(value)},
  {label:'Un número',valid:/[0-9]/.test(value)},
  {label:'Un símbolo, por ejemplo ! @ #',valid:[...value].some(c=>SYMBOLS.includes(c))},
];
export const isStrongPassword = value => passwordRules(value).every(rule=>rule.valid);
