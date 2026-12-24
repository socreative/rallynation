/**
 * The data files of the finished game. tools/manifest.mjs writes a list of them (path, size, fingerprint, pieces of the large ones). With that list everything is downloaded side by side from the first moment on,
 * in the order in which it is needed, is counted for the progress, and stays in the browser: the next visit reads it from there, only files whose fingerprint has changed are loaded again.
 *
 * A car and a stage need only some of the files; when the player chooses others, the missing ones are brought in the same way (bring()).
 *
 * Without a list (development) this is the plain Loader: a file is fetched when somebody asks for it.
 */
import { Loader } from '../core/loader';

interface Item { path: string; bytes: number; hash: string; /** cut into so many pieces: path.0, path.1 … */ parts?: number }
interface List { /** size of a piece */ part: number; files: Item[] }

const STORE = 'trollvei-84', LANES = 8;
/** The film look, the rain and the pages of the interface fetch their few files by themselves. */
const OWN = /^(grade|rain|ui)\//;
const ORDER = [/^music\//, /^(stage|skye)\/(track|run)\./, /^sky\/|^skye\/evening/, /^(stage|skye)\/(light|ground_light)/, /^car\d?\//, /^veg\/|^(stage|skye)\/(scatter|litter)/, /^(stage|skye)\//, /./], rank = (p: string) => ORDER.findIndex(r => r.test(p));
const wait = (ms: number) => new Promise(r => setTimeout(r, ms));

export class Files extends Loader {
  /** files of the list that nobody has asked for */
  get unused() { return this.items.filter(q => !this.asked.has(q.path)).map(q => q.path); }
  /** bytes that came over the network and out of the browser's store */
  network = 0; stored = 0;
  /** files that were asked for in advance; all of the list */ private items: Item[] = []; private kept: Item[] = []; private byPath = new Map<string, Item>(); private part = 0; private queue: Item[] = []; private here = new Map<string, Promise<Uint8Array>>(); private go = new Map<string, () => void>(); private asked = new Set<string>(); private store: Cache | null = null; private keep = false; private sum = 0; private all = 0; private wire = false;

  /** need = the files of the car and the stage that the page starts with. */
  override async init(need: (path: string) => boolean = () => true) {
    let list: List; try { const r = await fetch(this.base + 'manifest.json', { cache: 'no-cache' }); if (!r.ok) return; list = await r.json() as List; } catch { return; }
    this.part = list.part; this.kept = list.files.filter(q => !OWN.test(q.path)); for (const q of this.kept) this.byPath.set(q.path, q); try { if ('caches' in self) this.store = await caches.open(STORE); } catch { this.store = null; } await this.ahead(this.kept.filter(q => need(q.path)));
  }
  /** Files for another car or stage: downloaded side by side, the progress begins again. Done when all of them are here; whoever asks for them afterwards gets them at once. */
  async bring(need: (path: string) => boolean) { const list = this.kept.filter(q => need(q.path) && !this.here.has(q.path)); await this.ahead(list); await Promise.all(list.map(q => this.here.get(q.path))); }
  private async ahead(list: Item[]) {
    this.items.push(...list); this.sum = 0; this.all = list.reduce((n, q) => n + q.bytes, 0); this.wire = false; await this.room(list); this.queue = [...list].sort((a, b) => rank(a.path) - rank(b.path));
    for (const q of this.queue) { const p = new Promise<void>(ok => this.go.set(q.path, ok)).then(() => this.load(q)); p.catch(() => { /* whoever asks for the file hears of it */ }); this.here.set(q.path, p); } for (let i = 0; i < LANES; i++) this.next();
  }
  override get total() { return this.all; }
  /** "48 of 190 MB" while something comes over the network */
  get note() { const mb = (n: number) => (n / 1e6).toFixed(0); return this.wire && this.sum < this.all ? `${mb(this.sum)} of ${mb(this.all)} MB` : ''; }

  /** Does anything come over the network? */
  get online() { return this.wire; }

  override bytes(path: string): Promise<Uint8Array> {
    // not in the list: it does not exist. Asking would be wrong, some web hosts answer with the start page
    const q = this.byPath.get(path); if (!q) return this.kept.length && !OWN.test(path) ? Promise.reject(new Error(`404 ${this.base}${path}`)) : super.bytes(path); this.asked.add(path); let p = this.here.get(path);
    // whoever has the bytes keeps them, not this list; a second question reads the file from the store again
    if (p) { this.queue = this.queue.filter(x => x !== q); this.start(q); const drop = () => { this.here.delete(path); }; p.then(drop, drop); } else p = this.load(q); return p;
  }
  /** Everything is loaded: forget the bytes that nobody has asked for. */
  release() { this.here.clear(); }
  /** Some time after the start: throw old versions out of the store. */
  async tidy() {
    const s = this.store; if (!s) return; const good = new Set(this.kept.map(q => this.key(q))), root = new URL(this.base, location.href).href;
    try { for (const r of await s.keys()) if (r.url.startsWith(root) && !good.has(r.url)) await s.delete(r); } catch { /* next time */ }
  }

  // ---------------------------------------------------------------- one after another
  private start(q: Item) { const f = this.go.get(q.path); if (f) { this.go.delete(q.path); f(); } }
  private next() { const q = this.queue.shift(); if (!q) return; const p = this.here.get(q.path)!, on = () => this.next(); this.start(q); p.then(on, on); }

  // ---------------------------------------------------------------- one file
  private key(q: Item) { return new URL(`${this.base}${q.path}?h=${q.hash}`, location.href).href; }
  private async load(q: Item): Promise<Uint8Array> {
    let last = 0; const tell = (n: number) => { this.sum += n - last; last = n; this.onProgress(Math.min(1, this.sum / (this.all || 1)), q.path); };
    if (this.store) try { const r = await this.store.match(this.key(q)); if (r) { const b = new Uint8Array(await r.arrayBuffer()); if (b.length === q.bytes) { this.stored += b.length; tell(b.length); return b; } } } catch { /* then from the network */ }
    this.wire = true; const out = new Uint8Array(q.bytes), n = q.parts ?? 1, got = new Array(n).fill(0), url = (i: number) => `${this.base}${q.path}${q.parts ? '.' + i : ''}?v=${q.hash}`;
    await Promise.all(got.map((_, i) => this.piece(url(i), out.subarray(i * this.part * +(n > 1), n > 1 ? Math.min((i + 1) * this.part, q.bytes) : q.bytes), k => { got[i] = k; tell(got.reduce((a, b) => a + b)); })));
    this.network += q.bytes; if (this.store && this.keep) this.store.put(this.key(q), new Response(out as BlobPart as Blob, { headers: { 'content-length': String(q.bytes) } })).catch(() => { this.keep = false; }); return out;
  }
  /** Fills `out` from an address; tries again when the connection breaks. */
  private async piece(url: string, out: Uint8Array, tell: (n: number) => void) {
    let why: unknown; for (let k = 0; k < 4; k++) try {
      const r = await fetch(url, { cache: k ? 'reload' : this.keep ? 'no-store' : 'default' }); if (!r.ok) throw new Error(`${r.status} ${url}`); let n = 0; const add = (b: Uint8Array) => { if (n + b.length > out.length) throw new Error(`more than ${out.length} bytes: ${url}`); out.set(b, n); n += b.length; tell(n); };
      if (r.body) { const s = r.body.getReader(); try { for (;;) { const { done, value } = await s.read(); if (done) break; add(value); } } catch (e) { s.cancel().catch(() => {}); throw e; } } else add(new Uint8Array(await r.arrayBuffer()));
      if (n !== out.length) throw new Error(`${n} of ${out.length} bytes: ${url}`); return;
    } catch (e) { why = e; tell(0); if (/^Error: 4\d\d /.test(String(e))) break; await wait(500 * (k + 1)); }
    throw why;
  }

  /** Is there room in the store of the browser, which is large and lasting? When the disk is full, or in a private window, the ordinary cache has to do. */
  private async room(list: Item[]) {
    const s = this.store; if (!s) return; try {
      const have = new Set((await s.keys()).map(r => r.url)); let missing = 0; for (const q of list) if (!have.has(this.key(q))) missing += q.bytes; const e = await navigator.storage?.estimate?.().catch(() => null); this.keep = !e?.quota || e.quota - (e.usage ?? 0) > missing * 1.2;
    } catch { this.store = null; this.keep = false; }
  }
}
