/** Un documento leído como texto, con `with { loader: 'text' }`. Solo lo usan las pruebas. */
declare module '*.md' {
  const texto: string;
  export default texto;
}
