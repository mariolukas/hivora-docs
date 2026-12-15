// Public entry of the shared core: the hybrid recognizer behind one small interface. The docs
// widget and the website assistant both use it. The interface is frozen (core/README.md).
import { MAX_TREFFER, klemme, vorbereiten, type Treffer } from "./erkenner";
import { ErkennerClient, FRISTEN, type Fristen, type WorkerLike } from "./workerclient";

export { normalize } from "./normalize";
export { stufe, type Schwellen, type Stufe } from "./stufen";
export { denkzeit, type Denkart } from "./denkzeit";
export type { Treffer } from "./erkenner";
export type { Fristen } from "./workerclient";

export interface Kern {
  /** Starts the worker and loads the artifacts; resolves when ready. A failure rejects, the next call retries. */
  bereit(): Promise<void>;
  /** Top 5 by score, descending. Empty or meaningless input (e.g. only emoji) gives []. */
  erkenne(text: string): Promise<Treffer[]>;
  /** Terminates the worker; pending requests are rejected. */
  beende(): void;
}

const mitSchraegstrich = (basis: string): string => (basis.endsWith("/") ? basis : `${basis}/`);

/** `starteKern` with an injectable worker factory (tests). */
export function starteKernMit(neu: () => WorkerLike, basis: string, fristen: Fristen = FRISTEN): Kern {
  const client = new ErkennerClient(neu, `${mitSchraegstrich(basis)}artefakte/`, fristen);
  client.laden().catch(() => { /* reported by bereit()/erkenne(); the next call retries */ });
  return {
    bereit: () => client.laden(),
    async erkenne(text: string): Promise<Treffer[]> {
      const t = vorbereiten(text);
      if (t === null) return [];
      const treffer = await client.erkenne(t);
      return treffer
        .map((x) => ({ id: x.id, score: klemme(x.score) }))
        .sort((a, b) => b.score - a.score)
        .slice(0, MAX_TREFFER);
    },
    beende: () => client.beende(),
  };
}

/**
 * Starts the hybrid recognizer. `basis` is the URL (ending in "/") of the folder that holds
 * `worker-hybrid.js` and the `artefakte/` folder (`hybrid/`, `emb/`).
 */
export function starteKern(basis: string, fristen: Fristen = FRISTEN): Kern {
  const b = mitSchraegstrich(basis);
  return starteKernMit(() => new Worker(`${b}worker-hybrid.js`) as unknown as WorkerLike, b, fristen);
}
