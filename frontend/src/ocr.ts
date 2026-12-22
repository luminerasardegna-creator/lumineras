// Reads the text of the screenshots on the phone itself (public/ocr/worker.js): no AI service, no cost.
// Browser only: the reader needs a Web Worker.
export type OcrLine = { text: string; score: number; box: number[] };
export type OcrResult = { width: number; height: number; lines: OcrLine[] };

type Job = { file: File; crop?: number[]; done: (v: any) => void; fail: (e: Error) => void };

export const ocrSupported = () =>
  typeof window !== "undefined" && typeof Worker !== "undefined" && typeof OffscreenCanvas !== "undefined" && typeof WebAssembly !== "undefined";

export class ScreenshotReader {
  private idle: Worker[] = [];
  private all: Worker[] = [];
  private jobs: Job[] = [];
  private closed = false;

  constructor() {
    const nav = navigator as any;
    // two at a time only on phones with memory to spare
    const n = (nav.hardwareConcurrency || 2) >= 6 && (nav.deviceMemory || 4) >= 6 ? 2 : 1;
    for (let i = 0; i < n; i++) this.idle.push(this.start());
  }

  private start() {
    const w = new Worker("/ocr/worker.js");
    this.all.push(w);
    return w;
  }

  read(file: File): Promise<OcrResult> { return this.add({ file }); }
  poster(file: File, crop: number[]): Promise<Blob> { return this.add({ file, crop }).then((r) => r.photo); }

  private add(j: { file: File; crop?: number[] }): Promise<any> {
    return new Promise((done, fail) => { this.jobs.push({ ...j, done, fail }); this.next(); });
  }

  private next() {
    if (this.closed || !this.jobs.length || !this.idle.length) return;
    const w = this.idle.pop()!, job = this.jobs.shift()!;
    const free = (worker: Worker) => { if (!this.closed) { this.idle.push(worker); this.next(); } };
    w.onmessage = (e) => {
      if (e.data.error) job.fail(new Error(e.data.error)); else job.done(e.data);
      free(w);
    };
    // the reader itself broke (no connection at the first use, memory full): start a new one for the next picture
    w.onerror = (e) => {
      e.preventDefault?.();
      w.terminate();
      this.all = this.all.filter((x) => x !== w);
      job.fail(new Error(e.message || "worker"));
      if (!this.closed) free(this.start());
    };
    w.postMessage({ id: 1, file: job.file, crop: job.crop });
    this.next();
  }

  close() {
    this.closed = true;
    this.all.forEach((w) => w.terminate());
    this.jobs = [];
  }
}
