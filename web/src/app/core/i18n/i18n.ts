import { DOCUMENT } from '@angular/common';
import { Injectable, effect, inject, signal } from '@angular/core';
import { LANGUAGES, Language } from './language';
import { TEXTS, GENRES, Key } from './texts';

export * from './language';
export type { Key } from './texts';

const KEPT = 'language';

function isLanguage(value: unknown): value is Language {
  return LANGUAGES.includes(value as Language);
}

/** The language on screen, and every text in it. */
@Injectable({ providedIn: 'root' })
export class I18n {
  private readonly current = signal<Language>(first());
  readonly language = this.current.asReadonly();

  constructor() {
    const root = inject(DOCUMENT).documentElement;
    effect(() => (root.lang = this.current()));
  }

  /** Takes a language from the account or the switch, and remembers it in this browser. */
  adopt(language: unknown): void {
    if (isLanguage(language)) {
      this.current.set(language);
      localStorage.setItem(KEPT, language);
    }
  }

  // Arrow functions, so that templates can call them; reading the signal keeps them live.
  readonly t = (key: Key, values: Record<string, string | number> = {}): string =>
    TEXTS[key][LANGUAGES.indexOf(this.current())].replace(/\{(\w+)\}/g, (_, name) =>
      String(values[name]),
    );

  /** A score as this language writes it: 8.7 or 8,7. */
  readonly decimal = (value: number): string =>
    value.toLocaleString(this.current(), { minimumFractionDigits: 1, maximumFractionDigits: 1 });

  /** A language's name, from its two-letter code. */
  readonly languageName = (code: string): string =>
    capitalised(new Intl.DisplayNames(this.current(), { type: 'language' }).of(code) ?? code);

  readonly genres = (names: readonly string[]): string => names.map(this.genre).join(', ');

  readonly genre = (name: string): string =>
    capitalised(GENRES[name]?.[LANGUAGES.indexOf(this.current())] ?? name);
}

/** One way of writing a genre everywhere. */
function capitalised(name: string): string {
  return name.charAt(0).toUpperCase() + name.slice(1);
}

function first(): Language {
  const found = [localStorage.getItem(KEPT), ...navigator.languages.map((tag) => tag.slice(0, 2))];
  return found.find(isLanguage) ?? 'en';
}
