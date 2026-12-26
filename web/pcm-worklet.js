// Runs on the browser's sound thread. The microphone gives numbers from -1 to 1; Sarvam wants
// whole 16-bit numbers, so convert them and hand them over a tenth of a second at a time.
class Pcm extends AudioWorkletProcessor {
  constructor() {
    super();
    this.samples = new Int16Array(1600);
    this.filled = 0;
  }

  process(inputs) {
    const channel = inputs[0][0];
    if (channel) {
      for (const value of channel) {
        this.samples[this.filled++] = Math.max(-1, Math.min(1, value)) * 0x7fff;
        if (this.filled === this.samples.length) {
          this.port.postMessage(this.samples.buffer.slice(0));
          this.filled = 0;
        }
      }
    }
    return true; // keep running
  }
}
registerProcessor("pcm", Pcm);
