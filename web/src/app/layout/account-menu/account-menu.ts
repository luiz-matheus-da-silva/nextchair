import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { LucideCheck, LucideCopy, LucideLogOut } from '@lucide/angular';
import { AccountStore } from '../../core/account/account.store';
import { I18n } from '../../core/i18n/i18n';

@Component({
  selector: 'app-account-menu',
  imports: [LucideCheck, LucideCopy, LucideLogOut],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './account-menu.html',
  styleUrl: './account-menu.css',
})
export class AccountMenu {
  protected readonly t = inject(I18n).t;
  protected readonly accounts = inject(AccountStore);
  private readonly router = inject(Router);
  protected readonly copied = signal(false);

  /** The ID is how to come back from another browser (FR-02). */
  protected copy(id: string): void {
    void navigator.clipboard.writeText(id).then(() => this.copied.set(true));
  }

  protected leave(): void {
    this.copied.set(false);
    this.accounts.leave().subscribe(() => void this.router.navigateByUrl('/account'));
  }
}
