import { Routes } from '@angular/router';
import { needsAccount } from './features/account/account.guard';

export const routes: Routes = [
  {
    path: '',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/home/home-page').then((m) => m.HomePage),
  },
  {
    path: 'chat',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/chat/chat-page').then((m) => m.ChatPage),
  },
  {
    path: 'browse',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/titles/catalogue-page').then((m) => m.CataloguePage),
  },
  {
    path: 'watchlist',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/watchlist/watchlist-page').then((m) => m.WatchlistPage),
  },
  {
    path: 'titles/:id',
    canActivate: [needsAccount],
    loadComponent: () => import('./features/titles/title-page').then((m) => m.TitlePage),
  },
  {
    path: 'account',
    loadComponent: () => import('./features/account/account-page').then((m) => m.AccountPage),
  },
  {
    path: 'unavailable',
    loadComponent: () => import('./features/error/error-page').then((m) => m.ErrorPage),
  },
  {
    path: '**',
    loadComponent: () => import('./features/error/error-page').then((m) => m.ErrorPage),
  },
];
