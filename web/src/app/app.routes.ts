import { Routes } from '@angular/router';
import { needsAccount } from './features/account/account.guard';

export const routes: Routes = [
  {
    path: '',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/chat/chat-page').then((m) => m.ChatPage),
  },
  {
    path: 'account',
    loadComponent: () => import('./features/account/account-page').then((m) => m.AccountPage),
  },
  {
    path: 'titles',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/titles/catalogue-page').then((m) => m.CataloguePage),
  },
  {
    path: 'titles/:id',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/titles/title-page').then((m) => m.TitlePage),
  },
  {
    path: 'for-you',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/for-you/for-you-page').then((m) => m.ForYouPage),
  },
  { path: '**', redirectTo: '' },
];
