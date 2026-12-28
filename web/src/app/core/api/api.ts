import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, shareReplay } from 'rxjs';
import { Language } from '../i18n/language';
import {
  Account,
  Answer,
  Facets,
  Home,
  ReviewPage,
  TitleDetail,
  TitleFilters,
  TitlePage,
  TitleSummary,
} from './api.models';

export type * from './api.models';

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

  // The choices change only when the catalogue is seeded: asked once, then reused.
  // A failed request is not kept, so the next visit asks again.
  private readonly knownFacets = this.http
    .get<Facets>('/api/titles/facets')
    .pipe(shareReplay({ bufferSize: 1, refCount: false }));

  facets(): Observable<Facets> {
    return this.knownFacets;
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

  reviews(cursor: string | null): Observable<ReviewPage> {
    const params: Record<string, string> = cursor ? { cursor } : {};
    return this.http.get<ReviewPage>('/api/reviews', { params });
  }

  translateReview(id: string, index: number, language: Language): Observable<{ text: string }> {
    const url = `/api/titles/${encodeURIComponent(id)}/reviews/${index}/translation`;
    return this.http.get<{ text: string }>(url, { params: { language } });
  }

  home(): Observable<Home> {
    return this.http.get<Home>('/api/home');
  }

  similar(id: string): Observable<readonly TitleSummary[]> {
    return this.http.get<TitleSummary[]>(`/api/titles/${encodeURIComponent(id)}/similar`);
  }
}
