/**
 * Filmi otsingu tekst aadressist: /?otsing=täht -> "täht", ilma otsinguta "".
 * Seda kasutavad päis (HeaderSearch.vue) ja filmide leht (FilmsView.vue).
 */
export function searchFromRoute(route) {
  // /?otsing=a&otsing=b annab massiivi, siis võtame esimese
  const value = [route.query.otsing].flat()[0]
  return (value || '').trim()
}
