import { Injectable, inject, signal } from '@angular/core';
import { Answer, Api } from '../../core/api';
import { Message } from './message';

const UNREACHABLE = 'I could not be reached. Please try again in a moment.';

/** The conversation on screen. Only this calls the API for chat. */
@Injectable({ providedIn: 'root' })
export class ChatStore {
  private readonly api = inject(Api);
  private readonly list = signal<readonly Message[]>([]);
  private readonly offered = signal<readonly string[]>([]);
  private readonly waiting = signal(false);
  readonly messages = this.list.asReadonly();
  /** Shortcuts the server offers for the current reply. */
  readonly options = this.offered.asReadonly();
  readonly busy = this.waiting.asReadonly();

  private owner: string | null = null;

  /** Keeps what is on screen when the same account comes back from another page. */
  start(account: string, last: Answer | null): void {
    if (this.owner === account) {
      return;
    }
    this.owner = account;
    this.list.set(last ? [{ from: 'assistant', text: last.reply }] : []);
    this.offered.set(last?.options ?? []);
  }

  send(text: string): void {
    // One message at a time, so that a double click cannot answer twice.
    if (this.waiting() || !text.trim()) {
      return;
    }
    const previous = this.offered();
    this.add({ from: 'customer', text: text.trim() });
    this.offered.set([]);
    this.waiting.set(true);
    this.api.send(text.trim()).subscribe({
      next: ({ reply, options }) => this.finish(reply, options),
      // The shortcuts stay, so that the answer can be tried again.
      error: () => this.finish(UNREACHABLE, previous),
    });
  }

  private finish(reply: string, options: readonly string[]): void {
    this.add({ from: 'assistant', text: reply });
    this.offered.set(options);
    this.waiting.set(false);
  }

  private add(message: Message): void {
    this.list.update((messages) => [...messages, message]);
  }
}
