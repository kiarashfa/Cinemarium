import site from './site.config.ts';
import { defineE2E } from './standards/config.ts';

// The pages draw a WebGL scene; software rendering on a busy machine needs more than 30 s.
// One worker on CI: parallel WebGL pages starve each other's main thread, and the reject-cookie test
// then waits past its 60 s limit (see the failed run's "Test timeout" on document.fonts.ready).
export default defineE2E(site, { timeout: 60_000, workers: 1 });
