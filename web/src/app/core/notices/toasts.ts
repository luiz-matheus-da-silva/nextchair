import { Injectable, signal } from '@angular/core';

export interface ToastAction {
  readonly label: string;
  readonly run: () => void;
}

export interface Toast {
  readonly id: number;
  readonly kind: 'success' | 'error';
  readonly text: string;
  readonly action?: ToastAction;
}

/** Long enough to read a notice and reach its button. */
export const LIFETIME = 6000;

/** Short notices that something worked or did not (FR-78). */
@Injectable({ providedIn: 'root' })
export class Toasts {
  private readonly list = signal<readonly Toast[]>([]);
  readonly all = this.list.asReadonly();
  private readonly timers = new Map<number, ReturnType<typeof setTimeout>>();
  private next = 0;

  show(kind: Toast['kind'], text: string, action?: ToastAction): void {
    const id = ++this.next;
    // Only the latest few stay, so that quick taps cannot cover the page.
    this.list.update((toasts) => [...toasts.slice(-2), { id, kind, text, action }]);
    this.release(id);
  }

  /** While someone is on a notice, it waits for them. */
  hold(id: number): void {
    clearTimeout(this.timers.get(id));
  }

  release(id: number): void {
    this.hold(id);
    if (this.list().some((toast) => toast.id === id && toast.action)) {
      return;
    }
    this.timers.set(
      id,
      setTimeout(() => this.dismiss(id), LIFETIME),
    );
  }

  dismiss(id: number): void {
    this.hold(id);
    this.timers.delete(id);
    this.list.update((toasts) => toasts.filter((toast) => toast.id !== id));
  }
}
