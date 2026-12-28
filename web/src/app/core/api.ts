import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { Language } from './i18n';

export interface Answer {
  readonly reply: string;
  /** What can be answered with, besides free text. */
  readonly options: readonly string[];
  /** Titles the reply lists, to draw as posters. */
  readonly cards: readonly Card[];
  /** No model could answer. */
  readonly unavailable?: boolean;
}

export interface Card extends TitleSummary {
  readonly reason: string;
}

export interface Account {
  readonly id: string;
  readonly name: string;
  readonly language: Language;
  /** The last thing said, or the welcome. */
  readonly last: Answer;
}

export interface TitleSummary {
  readonly id: string;
  readonly name: string;
  readonly year: number;
  readonly kind: 'movie' | 'series';
  readonly genres: readonly string[];
  readonly stars: number | null;
  readonly verdict: 'liked' | 'disliked' | 'seen' | null;
  readonly in_watchlist: boolean;
  /** Addresses of the images, when fanart.tv has them. */
  readonly poster: string | null;
  readonly backdrop?: string | null;
}

export interface Review {
  readonly stars: number;
  readonly text: string;
  /** What the assistant read in the text. */
  readonly praised: readonly string[];
  readonly criticised: readonly string[];
}

export interface TitleDetail extends TitleSummary {
  readonly description: string;
  readonly synopsis?: string | null;
  readonly synopsis_url?: string | null;
  readonly directors: readonly string[];
  readonly cast: readonly string[];
  readonly review: Review | null;
}

export interface TitlePage {
  readonly items: readonly TitleSummary[];
  readonly next_cursor: string | null;
  readonly total: number;
}

export interface Facets {
  readonly genres: readonly string[];
  readonly decades: readonly number[];
  /** True when posters are shown, so their source is credited. */
  readonly posters: boolean;
}

export interface Suggested extends TitleSummary {
  readonly reason: string | null;
  readonly synopsis?: string | null;
}

export interface Row {
  readonly title: string;
  readonly items: readonly TitleSummary[];
}

export interface Home {
  readonly personal: boolean;
  readonly reviews: number;
  readonly pick: Suggested | null;
  readonly rows: readonly Row[];
}

export interface TitleFilters {
  readonly q?: string;
  readonly kind?: string;
  readonly genre?: string;
  readonly decade?: string;
}

/** The only place that knows the API's addresses. The account travels in a cookie. */
@Injectable({ providedIn: 'root' })
export class Api {
  private readonly http = inject(HttpClient);

  session(): Observable<Account> {
    return this.http.get<Account>('/api/session');
  }

  createAccount(name: string, language: Language): Observable<Account> {
    return this.http.post<Account>('/api/account', { name, language });
  }

  useAccount(id: string): Observable<Account> {
    return this.http.put<Account>('/api/session', { id });
  }

  leave(): Observable<unknown> {
    return this.http.delete('/api/session');
  }

  chooseLanguage(language: Language): Observable<unknown> {
    return this.http.put('/api/account/language', { language });
  }

  send(text: string): Observable<Answer> {
    return this.http.post<Answer>('/api/chat/messages', { text });
  }

  titles(filters: TitleFilters, cursor: string | null): Observable<TitlePage> {
    // Empty filters are left out: the server reads an absent one as "any".
    const params = Object.fromEntries(
      Object.entries({ ...filters, cursor }).filter(([, value]) => !!value),
    ) as Record<string, string>;
    return this.http.get<TitlePage>('/api/titles', { params });
  }

  facets(): Observable<Facets> {
    return this.http.get<Facets>('/api/titles/facets');
  }

  title(id: string): Observable<TitleDetail> {
    return this.http.get<TitleDetail>(`/api/titles/${encodeURIComponent(id)}`);
  }

  saveReview(id: string, stars: number, text: string): Observable<TitleDetail> {
    const url = `/api/titles/${encodeURIComponent(id)}/review`;
    return this.http.put<TitleDetail>(url, { stars, text });
  }

  deleteReview(id: string): Observable<unknown> {
    return this.http.delete(`/api/titles/${encodeURIComponent(id)}/review`);
  }

  setWatchlist(id: string, listed: boolean): Observable<unknown> {
    const url = `/api/titles/${encodeURIComponent(id)}/watchlist`;
    return listed ? this.http.put(url, null) : this.http.delete(url);
  }

  watchlist(): Observable<readonly TitleSummary[]> {
    return this.http.get<TitleSummary[]>('/api/watchlist');
  }

  home(): Observable<Home> {
    return this.http.get<Home>('/api/home');
  }

  similar(id: string): Observable<readonly TitleSummary[]> {
    return this.http.get<TitleSummary[]>(`/api/titles/${encodeURIComponent(id)}/similar`);
  }
}
