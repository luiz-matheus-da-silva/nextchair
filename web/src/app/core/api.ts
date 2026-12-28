import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

export interface Answer {
  readonly reply: string;
  /** What can be answered with, besides free text. */
  readonly options: readonly string[];
}

export interface Account {
  readonly id: string;
  readonly name: string;
  /** The last thing said, or the welcome. */
  readonly last: Answer;
}

/** The only place that knows the API's addresses. The account travels in a cookie. */
@Injectable({ providedIn: 'root' })
export class Api {
  private readonly http = inject(HttpClient);

  session(): Observable<Account> {
    return this.http.get<Account>('/api/session');
  }

  createAccount(name: string): Observable<Account> {
    return this.http.post<Account>('/api/account', { name });
  }

  useAccount(id: string): Observable<Account> {
    return this.http.put<Account>('/api/session', { id });
  }

  leave(): Observable<unknown> {
    return this.http.delete('/api/session');
  }

  send(text: string): Observable<Answer> {
    return this.http.post<Answer>('/api/chat/messages', { text });
  }
}
