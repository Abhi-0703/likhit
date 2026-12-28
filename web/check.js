// The upload form: two of the three ways in. (The third, listening live, is in live.js.)
const form = byId("form");
const problem = byId("problem");
const spoken = byId("spoken");
const recordButton = byId("record");
let way = "recording";
let clip = null; // the sound of a "from memory" recording
let recorder = null;

// Without the server there is nowhere to send files, so say so and hide the form.
needServer();

function choose() {
  way = location.hash === "#memory" ? "memory" : "recording";
  document.querySelectorAll("[data-for]").forEach((part) => (part.hidden = part.dataset.for !== way));
  document.querySelectorAll("[data-way]").forEach((link) => link.toggleAttribute("aria-current", link.dataset.way === way));
  problem.textContent = "";
}
window.addEventListener("hashchange", choose);
choose();

// The box for typing shows an example in the chosen language.
function showLanguage() {
  const talk = TALK[form.elements.language.value];
  byId("text").placeholder = talk.example;
  byId("text").lang = form.elements.language.value;
  byId("write-in").textContent = talk.english === "English" ? "English" : `${talk.english}, English or both`;
}
form.addEventListener("change", showLanguage);
showLanguage();

function stopRecording() {
  if (recorder && recorder.state === "recording") recorder.stop();
}

recordButton.addEventListener("click", async () => {
  if (recorder && recorder.state === "recording") return stopRecording();
  let microphone;
  try {
    microphone = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch {
    problem.textContent = "The microphone is not available. Allow it, or type what you were told.";
    return;
  }
  const pieces = [];
  recorder = new MediaRecorder(microphone);
  recorder.addEventListener("dataavailable", (event) => pieces.push(event.data));
  recorder.addEventListener("stop", () => {
    microphone.getTracks().forEach((track) => track.stop()); // turn the microphone off
    clip = new Blob(pieces, { type: recorder.mimeType });
    spoken.src = URL.createObjectURL(clip);
    spoken.hidden = false;
    recordButton.textContent = "record again";
  });
  recorder.start();
  recordButton.textContent = "stop recording";
  setTimeout(stopRecording, 29000);
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  problem.textContent = "";
  const audio = byId("audio-file").files[0];
  const papers = byId("document-file").files;
  const text = byId("text").value.trim();
  if (way === "recording" && !audio) return void (problem.textContent = "Choose the recording.");
  if (way === "memory" && !text && !clip) return void (problem.textContent = "Say or type what you were promised.");
  if (!papers.length) return void (problem.textContent = "Choose the document, or take photos of it.");

  const body = new FormData();
  body.append("kind", form.elements.kind.value);
  body.append("language", form.elements.language.value);
  await addDocument(body, papers);
  if (way === "recording") body.append("audio", audio);
  else {
    // A spoken memory is used in place of typed words.
    if (clip) body.append("audio", clip, "memory");
    else body.append("text", text);
  }
  await send(way === "recording" ? "v1/cases" : "v1/memory", body);
});

async function send(address, body) {
  const button = form.querySelector(".cta");
  button.disabled = true;
  problem.textContent = "Sending your files…";
  try {
    const response = await fetch(address, { method: "POST", body });
    const reply = await response.json();
    if (!response.ok) throw new Error(reply.error ? reply.error.message : "The server could not take these files.");
    location.href = `case.html?id=${encodeURIComponent(reply.id)}`;
  } catch (error) {
    problem.textContent = error instanceof TypeError ? "The server did not answer. Is it still running?" : error.message;
    button.disabled = false;
  }
}
