// Listen live: send the microphone to our server, and show a question when a promise is heard.
// The sound is also kept here in the browser, so the whole meeting can be checked afterwards.
const RATE = 16000;
const start = byId("start");
const stop = byId("stop");
const status = byId("status");
const problem = byId("problem");
let socket, context, microphone;
let chunks = [];

fetch("health")
  .then((response) => response.json())
  .then((reply) => (byId(reply.ok ? "online" : "offline").hidden = false))
  .catch(() => (byId("offline").hidden = false));

const kind = () => byId("form").elements.kind.value;

// A WAV file is a short header describing the sound, followed by the sound itself.
function wav(pieces) {
  const length = pieces.reduce((total, piece) => total + piece.byteLength, 0);
  const header = new DataView(new ArrayBuffer(44));
  const text = (at, word) => [...word].forEach((letter, i) => header.setUint8(at + i, letter.charCodeAt(0)));
  text(0, "RIFF");
  header.setUint32(4, 36 + length, true);
  text(8, "WAVEfmt ");
  header.setUint32(16, 16, true); // size of this part
  header.setUint16(20, 1, true); // plain numbers, not compressed
  header.setUint16(22, 1, true); // one channel
  header.setUint32(24, RATE, true);
  header.setUint32(28, RATE * 2, true); // bytes a second
  header.setUint16(32, 2, true); // bytes a sample
  header.setUint16(34, 16, true); // bits a sample
  text(36, "data");
  header.setUint32(40, length, true);
  return new Blob([header, ...pieces], { type: "audio/wav" });
}

function release() {
  if (microphone) microphone.getTracks().forEach((track) => track.stop());
  if (context) context.close();
  microphone = context = null;
}

// Stop the microphone, tell the server, and offer the full check.
function finish() {
  release();
  if (socket && socket.readyState === WebSocket.OPEN) socket.send("stop");
  stop.hidden = true;
  start.hidden = false;
  byId("partial").textContent = "";
  status.textContent = chunks.length ? "Stopped." : "";
  if (chunks.length) {
    byId("download").href = URL.createObjectURL(wav(chunks));
    byId("after").hidden = false;
  }
}

function card({ topic, heard, ask }) {
  const item = make("li");
  const said = make("p", "said", `“${heard}”`);
  const hindi = make("p", "ask-hi", ask.hi);
  said.lang = hindi.lang = "hi";
  item.append(make("p", "small", `Heard: ${topic}. Ask:`), hindi, make("p", "ask-en", ask.en), said);
  byId("cards").prepend(item); // the newest question on top
}

function receive(message) {
  const reply = JSON.parse(message.data);
  if (reply.event === "partial") byId("partial").textContent = reply.text;
  if (reply.event === "line") {
    byId("partial").textContent = "";
    byId("said").hidden = false;
    byId("lines").append(make("li", "", reply.text));
  }
  if (reply.event === "card") card(reply);
  if (reply.event === "error") {
    problem.textContent = reply.message;
    finish();
  }
  if (reply.event === "done") {
    socket.close();
    if (microphone) finish(); // the server reached its time limit
  }
}

start.addEventListener("click", async () => {
  problem.textContent = "";
  chunks = [];
  byId("cards").replaceChildren();
  byId("lines").replaceChildren();
  byId("after").hidden = true;
  start.hidden = true;
  status.textContent = "Connecting…";
  try {
    microphone = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false } });
    context = new AudioContext({ sampleRate: RATE });
    await context.audioWorklet.addModule("pcm-worklet.js");
    const worklet = new AudioWorkletNode(context, "pcm");
    context.createMediaStreamSource(microphone).connect(worklet);

    const address = new URL(`v1/live?kind=${kind()}`, location.href);
    address.protocol = location.protocol === "https:" ? "wss:" : "ws:";
    socket = new WebSocket(address);
    socket.addEventListener("message", receive);
    socket.addEventListener("close", () => {
      if (microphone) {
        problem.textContent = "The connection closed.";
        finish();
      }
    });
    worklet.port.onmessage = ({ data }) => {
      // Only keep sound once the server is ready, so the saved recording matches what was heard.
      if (socket.readyState !== WebSocket.OPEN || stop.hidden) return;
      chunks.push(data);
      socket.send(data);
    };
    socket.addEventListener("message", function ready(message) {
      if (JSON.parse(message.data).event !== "ready") return;
      socket.removeEventListener("message", ready);
      stop.hidden = false;
      status.textContent = "Listening. Questions will appear here.";
    });
  } catch {
    release();
    start.hidden = false;
    status.textContent = "";
    problem.textContent = "The microphone is not available. Allow it, or upload a recording instead.";
  }
});

stop.addEventListener("click", finish);

byId("check").addEventListener("click", async () => {
  const note = byId("after-problem");
  const paper = byId("document-file").files[0];
  if (!paper) return void (note.textContent = "Choose the document.");
  const body = new FormData();
  body.append("kind", kind());
  body.append("audio", wav(chunks), "meeting.wav");
  body.append("document", paper);
  note.textContent = "Sending the recording…";
  try {
    const response = await fetch("v1/cases", { method: "POST", body });
    const reply = await response.json();
    if (!response.ok) throw new Error(reply.error.message);
    location.href = `case.html?id=${encodeURIComponent(reply.id)}`;
  } catch (error) {
    note.textContent = error.message;
  }
});

// Leaving the page turns the microphone off.
window.addEventListener("pagehide", release);
