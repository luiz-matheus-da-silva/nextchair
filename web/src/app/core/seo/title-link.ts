/** A title's address carries its name, so that the address says what it is (FR-102). */
export function titleLink(title: { readonly id: string; readonly name: string }): string[] {
  const words = slug(title.name);
  return words ? ['/titles', title.id, words] : ['/titles', title.id];
}

/** Lower case, without accents, words joined by hyphens. Other alphabets keep their letters. */
export function slug(name: string): string {
  return name
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .replace(/[^\p{Letter}\p{Number}]+/gu, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 80);
}
