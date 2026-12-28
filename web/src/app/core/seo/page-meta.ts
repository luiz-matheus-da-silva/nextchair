import { DOCUMENT, Injectable, inject } from '@angular/core';
import { Meta, Title } from '@angular/platform-browser';

export interface Page {
  readonly name: string;
  readonly description: string;
  /** The address this screen is known by, without filters or other ways of reaching it. */
  readonly path: string;
  /** False for what belongs to one person or says something went wrong. */
  readonly index: boolean;
}

const SITE = 'NextWatch';
const MAX_DESCRIPTION = 155;

/** What the browser tab, a search engine and a shared link say about the screen (FR-102). */
@Injectable({ providedIn: 'root' })
export class PageMeta {
  private readonly document = inject(DOCUMENT);
  private readonly title = inject(Title);
  private readonly meta = inject(Meta);

  set({ name, description, path, index }: Page): void {
    const title = name ? `${name} · ${SITE}` : SITE;
    const said = shortened(description);
    const address = new URL(path, this.document.location.origin).href;
    this.title.setTitle(title);
    this.meta.updateTag({ name: 'description', content: said });
    this.meta.updateTag({ name: 'robots', content: index ? 'index, follow' : 'noindex' });
    this.meta.updateTag({ property: 'og:title', content: title });
    this.meta.updateTag({ property: 'og:description', content: said });
    this.meta.updateTag({ property: 'og:url', content: address });
    this.canonical(address);
  }

  private canonical(address: string): void {
    let link = this.document.head.querySelector<HTMLLinkElement>('link[rel="canonical"]');
    if (!link) {
      link = this.document.createElement('link');
      link.rel = 'canonical';
      this.document.head.appendChild(link);
    }
    link.href = address;
  }
}

/** Cut at a word, so that a description never ends in half of one. */
export function shortened(text: string): string {
  const flat = text.replace(/\s+/g, ' ').trim();
  if (flat.length <= MAX_DESCRIPTION) return flat;
  const cut = flat.slice(0, MAX_DESCRIPTION - 1);
  return `${cut.slice(0, cut.lastIndexOf(' '))}…`;
}
