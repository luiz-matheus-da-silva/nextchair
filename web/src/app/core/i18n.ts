import { Injectable, effect, inject, signal } from '@angular/core';
import { DOCUMENT } from '@angular/common';

export const LANGUAGES = ['en', 'es', 'pt'] as const;
export type Language = (typeof LANGUAGES)[number];
export const LANGUAGE_NAMES: Record<Language, string> = {
  en: 'English',
  es: 'Español',
  pt: 'Português',
};

/** One row per text, in the order of LANGUAGES, so that none can be missing (FR-83). */
type Row = readonly [en: string, es: string, pt: string];

const TEXTS = {
  language: ['Language', 'Idioma', 'Idioma'],
  home: ['Home', 'Inicio', 'Início'],
  browse: ['Browse', 'Explorar', 'Explorar'],
  chat: ['Chat', 'Chat', 'Chat'],
  mainNav: ['Main', 'Principal', 'Principal'],
  copyId: ['Copy ID', 'Copiar ID', 'Copiar ID'],
  copied: ['Copied', 'Copiado', 'Copiado'],
  switch: ['Switch', 'Cambiar', 'Trocar'],
  artCredit: ['Images from fanart.tv', 'Imágenes de fanart.tv', 'Imagens de fanart.tv'],
  who: ['Who is watching?', '¿Quién está viendo?', 'Quem está assistindo?'],
  accountNote: [
    'Your taste and watchlist stay with your account. No password.',
    'Tus gustos y tu lista quedan en tu cuenta. Sin contraseña.',
    'Seus gostos e sua lista ficam na sua conta. Sem senha.',
  ],
  yourName: ['Your name', 'Tu nombre', 'Seu nome'],
  start: ['Start', 'Empezar', 'Começar'],
  returnWithId: [
    'Or return with your account ID',
    'O vuelve con el ID de tu cuenta',
    'Ou volte com o ID da sua conta',
  ],
  continue: ['Continue', 'Continuar', 'Continuar'],
  noAccount: [
    'There is no account with that ID.',
    'No hay ninguna cuenta con ese ID.',
    'Não há conta com esse ID.',
  ],
  findTitle: ['Find something to watch', 'Encuentra algo para ver', 'Encontre algo para assistir'],
  conversation: ['Conversation', 'Conversación', 'Conversa'],
  typing: ['NextWatch is typing', 'NextWatch está escribiendo', 'NextWatch está digitando'],
  shortcuts: ['Shortcuts', 'Atajos', 'Atalhos'],
  message: ['Message', 'Mensaje', 'Mensagem'],
  example: [
    'For example: a funny series from the 2000s',
    'Por ejemplo: una serie divertida de los 2000',
    'Por exemplo: uma série engraçada dos anos 2000',
  ],
  send: ['Send', 'Enviar', 'Enviar'],
  you: ['You', 'Tú', 'Você'],
  unreachable: [
    'I could not be reached. Please try again in a moment.',
    'No se ha podido contactar. Inténtalo en un momento.',
    'Não foi possível responder. Tente daqui a pouco.',
  ],
  feelLike: [
    'What do you feel like watching?',
    '¿Qué te apetece ver?',
    'O que você quer assistir?',
  ],
  askLabel: ['Ask NextWatch', 'Pregunta a NextWatch', 'Pergunte ao NextWatch'],
  ask: ['Ask', 'Preguntar', 'Perguntar'],
  tonight: ['Tonight, for you', 'Esta noche, para ti', 'Hoje à noite, para você'],
  widelyKnown: ['Widely known', 'Muy conocidas', 'Muito conhecidos'],
  notPersonal: [
    "I don't know your taste yet, so this is not picked for you.",
    'Todavía no conozco tus gustos, así que esto no está elegido para ti.',
    'Ainda não conheço seu gosto, então isto não foi escolhido para você.',
  ],
  reviewFew: [
    'Review a few titles you have seen.',
    'Reseña algunos títulos que hayas visto.',
    'Avalie alguns títulos que você já viu.',
  ],
  reviewMore: ['Review more titles', 'Reseña más títulos', 'Avalie mais títulos'],
  toSharpen: ['to make this sharper.', 'para afinar la elección.', 'para escolhas mais certeiras.'],
  details: ['See details', 'Ver detalles', 'Ver detalhes'],
  homeFailed: [
    'Your home page could not be loaded.',
    'No se ha podido cargar tu inicio.',
    'Não foi possível carregar seu início.',
  ],
  tryAgain: ['Try again', 'Reintentar', 'Tentar de novo'],
  loading: ['Loading', 'Cargando', 'Carregando'],
  name: ['Name', 'Nombre', 'Nome'],
  type: ['Type', 'Tipo', 'Tipo'],
  genre: ['Genre', 'Género', 'Gênero'],
  decade: ['Decade', 'Década', 'Década'],
  any: ['All', 'Todos', 'Todos'],
  movies: ['Movies', 'Películas', 'Filmes'],
  seriesMany: ['Series', 'Series', 'Séries'],
  titleCount: ['{n} titles', '{n} títulos', '{n} títulos'],
  noMatch: [
    'No title matches. Try fewer filters.',
    'Ningún título coincide. Prueba con menos filtros.',
    'Nenhum título encontrado. Use menos filtros.',
  ],
  titlesFailed: [
    'The titles could not be loaded.',
    'No se han podido cargar los títulos.',
    'Não foi possível carregar os títulos.',
  ],
  showMore: ['Show more', 'Ver más', 'Ver mais'],
  posterOf: ['Poster of {name}', 'Póster de {name}', 'Pôster de {name}'],
  by: ['By', 'De', 'De'],
  with: ['With', 'Con', 'Com'],
  removeWatch: ['Remove from watchlist', 'Quitar de mi lista', 'Remover da lista'],
  addWatch: ['Add to watchlist', 'Añadir a mi lista', 'Adicionar à lista'],
  yourReview: ['Your review', 'Tu reseña', 'Sua avaliação'],
  stars: ['Stars', 'Estrellas', 'Estrelas'],
  ofFive: ['{n} of 5', '{n} de 5', '{n} de 5'],
  thoughts: [
    'What did you think? (optional)',
    '¿Qué te pareció? (opcional)',
    'O que você achou? (opcional)',
  ],
  private: [
    'Only you see it. The assistant reads it to choose better for you.',
    'Solo tú la ves. El asistente la lee para elegir mejor para ti.',
    'Só você vê. O assistente lê para escolher melhor para você.',
  ],
  saveReview: ['Save review', 'Guardar reseña', 'Salvar avaliação'],
  deleteReview: ['Delete review', 'Borrar reseña', 'Apagar avaliação'],
  praised: ['You praised:', 'Destacaste:', 'Você elogiou:'],
  criticised: ['You criticised:', 'Criticaste:', 'Você criticou:'],
  moreLike: ['More like this', 'Más como esto', 'Mais como este'],
  reviewSaved: ['Review saved.', 'Reseña guardada.', 'Avaliação salva.'],
  reviewDeleted: ['Review deleted.', 'Reseña borrada.', 'Avaliação apagada.'],
  titleFailed: [
    'This title could not be loaded.',
    'No se ha podido cargar este título.',
    'Não foi possível carregar este título.',
  ],
  actionFailed: [
    'That did not work. Please try again.',
    'No ha funcionado. Inténtalo de nuevo.',
    'Não deu certo. Tente novamente.',
  ],
  onWatchlist: ['On your watchlist: {name}', 'En tu lista: {name}', 'Na sua lista: {name}'],
  missingTitle: ['This page does not exist', 'Esta página no existe', 'Esta página não existe'],
  missingText: [
    'The address may be mistyped, or the page was moved.',
    'Puede que la dirección esté mal escrita o que la página se haya movido.',
    'O endereço pode estar errado, ou a página mudou de lugar.',
  ],
  offlineTitle: [
    'NextWatch is not responding',
    'NextWatch no responde',
    'O NextWatch não está respondendo',
  ],
  offlineText: [
    'The server cannot be reached. Nothing you saved is lost.',
    'No se puede contactar con el servidor. No se pierde nada de lo guardado.',
    'Não foi possível falar com o servidor. Nada do que você salvou se perde.',
  ],
  aiTitle: [
    'The assistant cannot answer now',
    'El asistente no puede responder ahora',
    'O assistente não consegue responder agora',
  ],
  aiText: [
    'The AI service is not responding. You can still browse and review titles.',
    'El servicio de IA no responde. Aún puedes explorar y reseñar títulos.',
    'O serviço de IA não está respondendo. Você ainda pode explorar e avaliar títulos.',
  ],
  goHome: ['Go to home', 'Ir al inicio', 'Ir para o início'],
  browseTitles: ['Browse titles', 'Explorar títulos', 'Explorar títulos'],
  myList: ['My list', 'Mi lista', 'Minha lista'],
  savedToast: ['{name} is on your list', '{name} está en tu lista', '{name} está na sua lista'],
  removedToast: [
    '{name} was removed from your list',
    '{name} se quitó de tu lista',
    '{name} saiu da sua lista',
  ],
  saveFailed: [
    'Your list could not be changed. Try again.',
    'No se ha podido cambiar tu lista. Inténtalo de nuevo.',
    'Não foi possível alterar sua lista. Tente novamente.',
  ],
  view: ['View list', 'Ver lista', 'Ver lista'],
  undo: ['Undo', 'Deshacer', 'Desfazer'],
  close: ['Close', 'Cerrar', 'Fechar'],
  emptyList: ['Nothing saved yet', 'Todavía no hay nada guardado', 'Nada salvo ainda'],
  emptyListText: [
    'Tap the bookmark on any title to keep it here.',
    'Toca el marcador de un título para guardarlo aquí.',
    'Toque no marcador de um título para guardá-lo aqui.',
  ],
  search: ['Search by name', 'Buscar por nombre', 'Buscar por nome'],
  clearSearch: ['Clear search', 'Borrar búsqueda', 'Limpar busca'],
  clearFilters: ['Clear filters', 'Quitar filtros', 'Limpar filtros'],
  allGenres: ['All genres', 'Todos los géneros', 'Todos os gêneros'],
  allDecades: ['All decades', 'Todas las décadas', 'Todas as décadas'],
  cast: ['Cast', 'Reparto', 'Elenco'],
  directedBy: ['Directed by', 'Dirección', 'Direção'],
  wikipedia: ['From Wikipedia (CC BY-SA)', 'De Wikipedia (CC BY-SA)', 'Da Wikipédia (CC BY-SA)'],
  synopsis: ['Synopsis', 'Sinopsis', 'Sinopse'],
  chatHint: ['Say it in your own words.', 'Dilo con tus palabras.', 'Diga com suas palavras.'],
  idea1: [
    'A funny series from the 2000s',
    'Una serie divertida de los 2000',
    'Uma série engraçada dos anos 2000',
  ],
  idea2: ['Something like Alien', 'Algo como Alien', 'Algo como Alien'],
  idea3: [
    'A tense thriller, no horror',
    'Un thriller tenso, sin terror',
    'Um suspense tenso, sem terror',
  ],
  editReview: ['Edit', 'Editar', 'Editar'],
  cancel: ['Cancel', 'Cancelar', 'Cancelar'],
  stars1: ['Awful', 'Pésima', 'Péssimo'],
  stars2: ['Weak', 'Floja', 'Fraco'],
  stars3: ['Fair', 'Regular', 'Regular'],
  stars4: ['Good', 'Buena', 'Bom'],
  stars5: ['Excellent', 'Excelente', 'Excelente'],
  movie: ['Movie', 'Película', 'Filme'],
  series: ['Series', 'Serie', 'Série'],
} satisfies Record<string, Row>;

export type Key = keyof typeof TEXTS;

const GENRES: Record<string, Row> = {
  action: ['action', 'acción', 'ação'],
  adventure: ['adventure', 'aventura', 'aventura'],
  animation: ['animation', 'animación', 'animação'],
  biography: ['biography', 'biografía', 'biografia'],
  comedy: ['comedy', 'comedia', 'comédia'],
  crime: ['crime', 'crimen', 'crime'],
  documentary: ['documentary', 'documental', 'documentário'],
  drama: ['drama', 'drama', 'drama'],
  family: ['family', 'familiar', 'família'],
  fantasy: ['fantasy', 'fantasía', 'fantasia'],
  history: ['history', 'historia', 'história'],
  horror: ['horror', 'terror', 'terror'],
  musical: ['musical', 'musical', 'musical'],
  mystery: ['mystery', 'misterio', 'mistério'],
  romance: ['romance', 'romance', 'romance'],
  'science fiction': ['science fiction', 'ciencia ficción', 'ficção científica'],
  sport: ['sport', 'deporte', 'esporte'],
  thriller: ['thriller', 'suspense', 'suspense'],
  war: ['war', 'guerra', 'guerra'],
  western: ['western', 'wéstern', 'faroeste'],
};

const KEPT = 'language';

function isLanguage(value: unknown): value is Language {
  return LANGUAGES.includes(value as Language);
}

/** The language on screen, and every text in it. */
@Injectable({ providedIn: 'root' })
export class I18n {
  private readonly current = signal<Language>(first());
  readonly language = this.current.asReadonly();

  constructor() {
    const root = inject(DOCUMENT).documentElement;
    effect(() => (root.lang = this.current()));
  }

  /** Takes a language from the account or the switch, and remembers it in this browser. */
  adopt(language: unknown): void {
    if (isLanguage(language)) {
      this.current.set(language);
      localStorage.setItem(KEPT, language);
    }
  }

  // Arrow functions, so that templates can call them; reading the signal keeps them live.
  readonly t = (key: Key, values: Record<string, string | number> = {}): string =>
    TEXTS[key][LANGUAGES.indexOf(this.current())].replace(/\{(\w+)\}/g, (_, name) =>
      String(values[name]),
    );

  readonly genres = (names: readonly string[]): string => names.map(this.genre).join(', ');

  readonly genre = (name: string): string =>
    capitalised(GENRES[name]?.[LANGUAGES.indexOf(this.current())] ?? name);
}

/** One way of writing a genre everywhere. */
function capitalised(name: string): string {
  return name.charAt(0).toUpperCase() + name.slice(1);
}

function first(): Language {
  const found = [localStorage.getItem(KEPT), ...navigator.languages.map((tag) => tag.slice(0, 2))];
  return found.find(isLanguage) ?? 'en';
}
