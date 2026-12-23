import { defineSite } from './standards/site.ts';

export default defineSite({
  name: 'Cinemarium',
  dir: 'dist',
  base: '/Cinemarium/',
  // The club draws its 3D scene every frame.
  stillCookieBar: true,
});
