// Listen live: send the microphone to our server, and when a promise is heard, show a question
// and what the paper says about it.
// The sound is also kept here in the browser, so the whole meeting can be checked afterwards.
const RATE = 16000;
const start = byId("start");
const stop = byId("stop");
const status = byId("status");
const problem = byId("problem");
let socket, context, microphone;
let chunks = [];
let paper = null; // the id of the paper the server has read
let reading = 0; // which upload of the paper we are waiting for

needServer();

const kind = () => byId("form").elements.kind.value;
const spokenIn = () => byId("form").elements.language.value;
const papers = () => byId("document-file").files;

// Send the paper as soon as it is chosen, and wait until it has been read.
async function readPaper() {
  const turn = ++reading;
  const note = byId("paper-status");
  paper = null;
  problem.textContent = "";
  start.disabled = false;
  if (!papers().length) return void (note.textContent = "");
  start.disabled = true;
  note.textContent = "Reading the paper. This takes about a minute…";
  try {
    const body = new FormData();
    body.append("kind", kind());
    await addDocument(body, papers());
    let response = await fetch("v1/papers", { method: "POST", body });
    let reply = await response.json();
    if (!response.ok) throw new Error(reply.error.message);
    const id = reply.id;
    do {
      await new Promise((done) => setTimeout(done, 2000));
      response = await fetch(`v1/papers/${id}`);
      reply = await response.json();
      if (!response.ok) throw new Error(reply.error.message);
      if (turn !== reading) return; // another paper was chosen meanwhile
    } while (reply.status === "queued" || reply.status === "working");
    if (reply.status !== "done") throw new Error(reply.error);
    paper = id;
    note.textContent = "The paper is read. Likhit will check what it hears against it.";
  } catch (error) {
    if (turn !== reading) return;
    note.textContent = `${error.message} You can still listen, with questions only.`;
  }
  start.disabled = false;
}

byId("document-file").addEventListener("change", readPaper);
// The paper is read differently for a loan, so read it again if that choice changes.
byId("form").addEventListener("change", (event) => {
  if (event.target.name === "kind" && papers().length) readPaper();
});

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
  offerSlip();
}

function card({ id, topic, topicLocal, heard, ask, checking }) {
  const item = make("li");
  item.dataset.card = id;
  Object.assign(item.dataset, { said: heard, topic, topicLocal });
  const said = make("p", "said", `“${heard}”`);
  const local = make("p", "ask-local", ask.local);
  said.lang = local.lang = spokenIn();
  item.append(make("p", "small", `Heard: ${topic}`), said,
    make("div", "answer", checking ? "Checking the paper…" : ""), make("p", "small", "Ask:"), local);
  if (ask.en !== ask.local) item.append(make("p", "ask-en", ask.en)); // an English talk needs it once
  byId("cards").prepend(item); // the newest on top
}

// What the paper says, added to a card that is already showing.
function checked({ id, results, note, maybe }) {
  const item = document.querySelector(`[data-card="${id}"]`);
  if (!item) return;
  const answer = item.querySelector(".answer");
  answer.replaceChildren();
  if (maybe) item.dataset.maybe = "yes"; // nothing to ask anyone to sign
  if (note) answer.append(make("p", "small-note", note));
  for (const result of results) {
    const local = make("p", "answer-local", result.headlineLocal);
    local.lang = spokenIn();
    answer.append(make("p", `verdict is-${result.verdict}`, VERDICTS[result.verdict].word),
      make("p", "answer-en", result.headline));
    if (result.headlineLocal !== result.headline) answer.append(local);
    answer.append(make("p", "small-note", result.caption));
    if (result.passage) answer.append(make("blockquote", "", result.passage));
  }
  if (results.length) item.dataset.verdict = results[0].verdict; // the worst comes first
  offerSlip();
}

function withdrawn({ id }) {
  const item = document.querySelector(`[data-card="${id}"]`);
  if (!item) return;
  item.classList.add("withdrawn");
  item.querySelector(".answer").replaceChildren(make("p", "small-note", "Taken back just afterwards."));
  offerSlip();
}

// Keep what was promised and is not clearly written, for the seller to sign.
function offerSlip() {
  const lines = [...byId("cards").children].reverse()
    .filter((item) => !item.classList.contains("withdrawn") && !item.dataset.maybe && item.dataset.verdict !== "written")
    .map(({ dataset }) => ({ said: dataset.said, topic: dataset.topic, topicLocal: dataset.topicLocal, verdict: dataset.verdict }));
  sessionStorage.setItem("likhit_slip", JSON.stringify({ language: spokenIn(), lines }));
  byId("slip-link").hidden = !lines.length || !stop.hidden;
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
  if (reply.event === "checked") checked(reply);
  if (reply.event === "withdrawn") withdrawn(reply);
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
  byId("slip-link").hidden = true;
  sessionStorage.removeItem("likhit_slip");
  byId("lines").lang = byId("partial").lang = spokenIn();
  start.hidden = true;
  status.textContent = "Connecting…";
  try {
    microphone = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false } });
    context = new AudioContext({ sampleRate: RATE });
    await context.audioWorklet.addModule("pcm-worklet.js");
    const worklet = new AudioWorkletNode(context, "pcm");
    context.createMediaStreamSource(microphone).connect(worklet);

    const address = new URL(`v1/live?kind=${kind()}&language=${spokenIn()}${paper ? `&paper=${paper}` : ""}`, location.href);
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
      status.textContent = paper ? "Listening. What the paper says will appear here." : "Listening. Questions will appear here.";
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
  if (!papers().length) return void (note.textContent = "Choose the paper above.");
  const body = new FormData();
  body.append("kind", kind());
  body.append("language", spokenIn());
  body.append("audio", wav(chunks), "meeting.wav");
  await addDocument(body, papers());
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
