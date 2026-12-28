/** TMDB's smaller copy of an image, a fraction of the bytes. */
export function preview(address: string): string {
  return address.replace('/t/p/w500/', '/t/p/w185/').replace('/t/p/w1280/', '/t/p/w780/');
}
