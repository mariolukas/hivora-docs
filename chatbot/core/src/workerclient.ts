// Client for one recognizer worker (protocol of worker.ts) used by the dialog page and the docs
// widget. Every request carries an id and replies are matched by it. A failure never leaves a
// caller waiting: an error reply rejects its request, a request or the start that takes too long
// rejects, and a broken worker (error event, error reply without id, timeout) is dropped so the
// next call starts a fresh one.
import type { Treffer } from "./erkenner";

/** The part of `Worker` the client uses (a fake in the tests). */
export interface WorkerLike {
  postMessage(m: unknown): void;
  terminate(): void;
  onmessage: ((ev: { data: any }) => void) | null;
  onerror: ((ev: { message?: string }) => void) | null;
}

export class Zeitueberschreitung extends Error {}

export type Fristen = { laden: number; erkennen: number };
/** Loading fetches several MB of artifacts (slow phones); a single recognition takes milliseconds. */
export const FRISTEN: Fristen = { laden: 60_000, erkennen: 10_000 };

type Offen = { ok: (t: Treffer[]) => void; fehler: (e: Error) => void; uhr: ReturnType<typeof setTimeout> };

export class ErkennerClient {
  private w: WorkerLike | null = null;
  private bereit: Promise<void> | null = null;
  private ladeFehler: ((e: Error) => void) | null = null;
  private ladeUhr: ReturnType<typeof setTimeout> | undefined;
  private letzteId = 0;
  private offen = new Map<number, Offen>();

  constructor(private neu: () => WorkerLike, private basis: string, private fristen: Fristen = FRISTEN) {}

  /** Starts the worker once; after a failure the next call starts a new one. */
  laden(): Promise<void> {
    if (this.bereit) return this.bereit;
    this.bereit = new Promise<void>((ok, fehler) => {
      const w = this.neu();
      this.w = w;
      this.ladeFehler = fehler;
      this.ladeUhr = setTimeout(
        () => this.verwerfe(w, new Zeitueberschreitung(`laden: keine Antwort nach ${this.fristen.laden} ms`)),
        this.fristen.laden);
      w.onerror = (e) => this.verwerfe(w, new Error(`worker: ${e?.message ?? "Fehler"}`));
      w.onmessage = (ev) => {
        const m = ev.data;
        if (m.typ === "geladen") {
          clearTimeout(this.ladeUhr);
          this.ladeFehler = null;
          ok();
        } else if (m.typ === "treffer") {
          this.erledige(m.id)?.ok(m.treffer);
        } else if (m.typ === "fehler") {
          const e = new Error(m.meldung);
          // An error of one request rejects that request; one without id means the worker failed.
          if (m.id != null) this.erledige(m.id)?.fehler(e);
          else this.verwerfe(w, e);
        }
      };
      w.postMessage({ typ: "laden", basis: this.basis });
    });
    return this.bereit;
  }

  async erkenne(text: string): Promise<Treffer[]> {
    await this.laden();
    const w = this.w;
    if (!w) throw new Error("worker verworfen");
    const id = ++this.letzteId;
    return new Promise<Treffer[]>((ok, fehler) => {
      const uhr = setTimeout(() => {
        // A worker that does not answer is presumed stuck: drop it (and reject the others too).
        this.erledige(id)?.fehler(new Zeitueberschreitung(`erkennen: keine Antwort nach ${this.fristen.erkennen} ms`));
        this.verwerfe(w, new Zeitueberschreitung("worker verworfen"));
      }, this.fristen.erkennen);
      this.offen.set(id, { ok, fehler, uhr });
      w.postMessage({ typ: "erkenne", text, id });
    });
  }

  /** Terminates the worker and rejects the start and every pending request. */
  beende(): void {
    if (this.w) this.verwerfe(this.w, new Error("worker beendet"));
  }

  /** Removes a pending request (unknown or already settled ids give undefined). */
  private erledige(id: number): Offen | undefined {
    const o = this.offen.get(id);
    if (!o) return undefined;
    clearTimeout(o.uhr);
    this.offen.delete(id);
    return o;
  }

  /** Rejects the start and every pending request of `w` and forgets the worker. */
  private verwerfe(w: WorkerLike, e: Error): void {
    if (w !== this.w) return; // an old worker, already dropped
    clearTimeout(this.ladeUhr);
    this.ladeFehler?.(e);
    this.ladeFehler = null;
    for (const id of [...this.offen.keys()]) this.erledige(id)?.fehler(e);
    w.onmessage = null;
    w.onerror = null;
    w.terminate();
    this.w = null;
    this.bereit = null;
  }
}
