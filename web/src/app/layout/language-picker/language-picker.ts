import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { LucideGlobe } from '@lucide/angular';
import { AccountStore } from '../../core/account/account.store';
import { Api } from '../../core/api/api';
import { I18n, LANGUAGES, LANGUAGE_NAMES, Language } from '../../core/i18n/i18n';
import { Toasts } from '../../core/notices/toasts';

@Component({
  selector: 'app-language-picker',
  imports: [LucideGlobe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './language-picker.html',
  styleUrl: './language-picker.css',
})
export class LanguagePicker {
  private readonly toasts = inject(Toasts);
  protected readonly i18n = inject(I18n);
  protected readonly t = this.i18n.t;
  protected readonly languages = LANGUAGES;
  protected readonly names = LANGUAGE_NAMES;
  private readonly api = inject(Api);
  private readonly accounts = inject(AccountStore);

  protected choose(event: Event): void {
    const language = (event.target as HTMLSelectElement).value as Language;
    if (!this.accounts.account()) {
      this.i18n.adopt(language);
      return;
    }
    // The screen changes once the server has it, so that reloaded texts arrive translated.
    this.api.chooseLanguage(language).subscribe({
      next: () => this.i18n.adopt(language),
      error: () => this.toasts.show('error', this.t('actionFailed')),
    });
  }
}
