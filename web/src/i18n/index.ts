import { en } from './en.ts';
import { zh } from './zh.ts';

export const catalogs = { en, zh };
export type Language = keyof typeof catalogs;
export type Catalog = typeof en;
const preferenceKey = 'printflow-language';

export function isLanguage(value: string | null): value is Language {
  return value !== null && Object.hasOwn(catalogs, value);
}

export function resolveLanguage(preference: string | null, locales: readonly string[]): Language {
  if (isLanguage(preference)) return preference;
  for (const locale of locales) {
    const base = locale.toLowerCase().split(/[-_]/)[0];
    if (isLanguage(base)) return base;
  }
  return 'en';
}

export function browserLanguage(): Language {
  let preference: string | null = null;
  try { preference = localStorage.getItem(preferenceKey); } catch { /* storage may be blocked */ }
  return resolveLanguage(preference, [...(navigator.languages ?? []), navigator.language]);
}

export function rememberLanguage(language: Language) {
  try { localStorage.setItem(preferenceKey, language); } catch { /* keep the choice for this tab */ }
}
