import {
  LucideBookmark,
  LucideBookmarkMinus,
  LucideBookmarkPlus,
  LucideChevronRight,
  LucideEye,
  LucideFilm,
  LucideShuffle,
  LucideSparkles,
  LucideThumbsDown,
  LucideThumbsUp,
  LucideTv,
  LucideUndo2,
  LucideUser,
} from '@lucide/angular';

// The server words the options, so each is known in the three languages.
const ICONS = [
  [LucideFilm, 'Recommend a movie', 'Recomienda una película', 'Recomendar um filme'],
  [LucideTv, 'Recommend a series', 'Recomienda una serie', 'Recomendar uma série'],
  [LucideBookmark, 'My watchlist', 'Mi lista', 'Minha lista'],
  [LucideUser, 'What you know about me', 'Qué sabes de mí', 'O que você sabe sobre mim'],
  [LucideBookmarkPlus, 'Add to watchlist', 'Añadir a mi lista', 'Adicionar à lista'],
  [LucideBookmarkMinus, 'Remove from watchlist', 'Quitar de mi lista', 'Remover da lista'],
  [LucideThumbsUp, 'I liked it', 'Me gustó', 'Gostei'],
  [LucideThumbsDown, 'Not for me', 'No es para mí', 'Não é para mim'],
  [LucideEye, 'I have seen it', 'Ya la vi', 'Já vi'],
  [LucideSparkles, 'More like this', 'Más como esto', 'Mais como este'],
  [LucideShuffle, 'Something else', 'Otra cosa', 'Outra coisa'],
  [LucideUndo2, 'Undo', 'Deshacer', 'Desfazer'],
] as const;

/** A picture beside the label, never instead of it. Titles and genres get a plain arrow. */
export function iconFor(option: string) {
  const found = ICONS.find(([, ...labels]) => (labels as readonly string[]).includes(option));
  return found?.[0] ?? LucideChevronRight;
}
