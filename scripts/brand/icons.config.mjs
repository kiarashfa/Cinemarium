/**
 * Cinemarium's app icons: what `icons.mjs` draws. Everything site-specific lives here; the layout it is poured
 * into is `icons.mjs`.
 *
 * The ground colour is the background token of `src/styles/tokens.css`, copied as hex because the icons are
 * rendered outside the browser. Re-run `npm run brand:icons` after changing it.
 */
const fontsource = (pkg, file) => `node_modules/@fontsource/${pkg}/files/${file}`;

export default {
  name: 'Cinemarium',

  cardTheme: 'dark',
  colors: {
    background: '#070707',
  },

  fonts: {
    display: {
      family: 'Bodoni Moda',
      weight: 400,
      tracking: -1,
      files: [
        { path: fontsource('bodoni-moda', 'bodoni-moda-latin-400-normal.woff'), weight: 400 },
      ],
    },
    italic: {
      family: 'Cormorant Garamond',
      files: [
        {
          path: fontsource('cormorant-garamond', 'cormorant-garamond-latin-300-italic.woff'),
          weight: 300,
          style: 'italic',
        },
      ],
    },
    body: {
      family: 'Manrope',
      files: [
        { path: fontsource('manrope', 'manrope-latin-400-normal.woff'), weight: 400 },
        { path: fontsource('manrope', 'manrope-latin-500-normal.woff'), weight: 500 },
      ],
    },
  },

  /** The favicon is drawn in fixed colours: nothing to resolve. */
  mark(svg) {
    return svg;
  },
};
