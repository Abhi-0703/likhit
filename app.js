// The case: play a sentence from the recording and show what the document says about it.
// Every fact comes from CASE: the prepared case in case-data.js, or your own, from the server.
const audio = byId("audio");
const list = byId("said-list");
const pageWindow = byId("page-window");
const page = byId("page");
const paper = CASE.paper || "policy";
// Where the recording is. It is null when there is none, as in a case checked from memory.
const recording = CASE.audio === undefined ? "media/pitch.mp3" : CASE.audio;
// Your own document's pages replace the pictures of the prepared one.
if (CASE.pages) {
  page.querySelectorAll(".page-image").forEach((image) => image.remove());
  CASE.pages.forEach((source, i) => {
    const image = make("img", "page-image");
    image.src = source;
    image.alt = `Page ${i + 1} of the ${paper}`;
    image.hidden = i > 0;
    page.insertBefore(image, byId("marks"));
  });
}
const pageImages = document.querySelectorAll(".page-image");
const marks = byId("marks");
const clock = byId("clock"); // only the landing page has one
const voice = new Audio(); // reads a result aloud in the language of the talk
const spokenIn = CASE.language || "hi";
const talk = TALK[spokenIn];
const readButton = byId("read-aloud");

const headlineLine = Math.max(0, CASE.lines.findIndex((line) => line.type === "guaranteed_return"));
let selected = headlineLine;
let playing = null; // the button whose sentence is being heard
let from = 0;
let until = 0;
let language = "en"; // "en", or "local" for the language of the talk

// The words around a result, in English and in the language of the talk.
const WORDS = {
  en: {
    ask: "Before you sign, ask",
    hear: `Hear it in ${talk.english}`,
    stop: "Stop",
    verdict: (verdict) => VERDICTS[verdict].full.replace("policy", paper),
    word: (verdict) => VERDICTS[verdict].word,
    caption: (line) => line.caption,
    how: (line) => line.how,
  },
  local: {
    ask: talk.ask,
    hear: talk.hear,
    stop: talk.stop,
    verdict: (verdict) => talk.verdicts[verdict],
    word: (verdict) => talk.verdicts[verdict],
    caption: (line) => (line.marks.length ? talk.page(line.marks[0].page) : line.verdict === "not_found" ? talk.nothing : talk.unsure),
    how: (line) => (line.how.startsWith("Worked out in code") ? talk.inCode : talk.byModel),
  },
};
const code = () => (language === "local" ? spokenIn : "en"); // for the lang attribute

// Fetch the whole recording so that jumping to a sentence works on any host.
// If that is not possible (the page opened as a plain file), the plain path is used.
if (recording) {
  if (!audio.getAttribute("src")) audio.src = recording;
  fetch(recording)
    .then((response) => (response.ok ? response.blob() : Promise.reject(response.status)))
    .then((blob) => {
      if (!playing) audio.src = URL.createObjectURL(blob);
    })
    .catch(() => {});
}

function setPlaying(button) {
  if (playing) playing.classList.remove("is-playing");
  playing = button;
  if (button) button.classList.add("is-playing");
  document.body.classList.toggle("is-sounding", Boolean(button));
  if (!button && clock) clock.textContent = "00:00";
}

function play(line, button) {
  voice.pause();
  if (!recording) return; // nothing was recorded
  if (button && playing === button && !audio.paused) {
    audio.pause();
    return;
  }
  from = line.start;
  until = line.end;
  setPlaying(button);
  if (audio.readyState > 0) audio.currentTime = from;
  audio.play().catch(() => setPlaying(null));
}

// If the recording was still loading when play was pressed, jump once it is ready.
audio.addEventListener("loadedmetadata", () => {
  if (playing) audio.currentTime = from;
});
audio.addEventListener("timeupdate", () => {
  const heard = Math.max(0, Math.round(audio.currentTime - from));
  if (playing && clock) clock.textContent = `00:${String(heard).padStart(2, "0")}`;
  if (audio.currentTime >= until) audio.pause();
});
audio.addEventListener("pause", () => setPlaying(null));

// Highlight the passages on the current page and scroll the page so they are in view.
function framePage(line) {
  const pageNumber = line.marks.length ? line.marks[0].page : 1;
  pageImages.forEach((image, i) => (image.hidden = i !== pageNumber - 1));

  const shown = line.marks.filter((mark) => mark.page === pageNumber);
  marks.replaceChildren(
    ...shown.map(({ box: [left, top, right, bottom] }) => {
      const mark = make("span", "mark sweep");
      mark.style.left = `${left * 100 - 0.8}%`;
      mark.style.top = `${top * 100 - 0.3}%`;
      mark.style.width = `${(right - left) * 100 + 1.6}%`;
      mark.style.height = `${(bottom - top) * 100 + 0.6}%`;
      return mark;
    }),
  );

  const top = shown.length ? Math.min(...shown.map((mark) => mark.box[1])) : 0.08;
  const bottom = shown.length ? Math.max(...shown.map((mark) => mark.box[3])) : 0.3;
  const wanted = ((top + bottom) / 2) * page.offsetHeight - pageWindow.offsetHeight / 2;
  const lowest = page.offsetHeight - pageWindow.offsetHeight;
  page.style.transform = `translate(-50%, ${-Math.max(0, Math.min(wanted, lowest))}px)`;
}

function show(index) {
  if (!CASE.lines[index]) return; // no promise was found
  selected = index;
  voice.pause();
  list.querySelectorAll("button").forEach((button, i) => button.setAttribute("aria-pressed", i === index));
  describe();
  framePage(CASE.lines[index]);
}

// The words about the chosen sentence, in the chosen language.
function describe() {
  const line = CASE.lines[selected];
  if (!line) return;
  const words = WORDS[language];

  byId("verdict").textContent = words.verdict(line.verdict);
  byId("verdict").className = `verdict is-${line.verdict}`;
  byId("headline").textContent = language === "local" ? line.headlineLocal : line.headline;
  byId("headline").lang = code();
  byId("caption").textContent = words.caption(line);
  byId("how").textContent = words.how(line);
  byId("ask-box").hidden = !line.ask;
  byId("ask-label").textContent = words.ask;
  byId("verdict").lang = byId("ask-label").lang = readButton.lang = code();
  byId("ask").textContent = line.ask ? line.ask.local : "";
  byId("ask").lang = spokenIn;
  byId("meaning").textContent = line.ask && language === "en" && line.ask.en !== line.ask.local ? line.ask.en : "";
  readButton.hidden = !line.speech;
  readButton.textContent = words.hear;
}

// The sentence list carries the verdict and the topic, so it is redrawn when the language changes.
function labelList() {
  list.querySelectorAll("button").forEach((button, i) => {
    const line = CASE.lines[i];
    button.querySelector(".verdict").textContent = WORDS[language].word(line.verdict);
    button.querySelector(".topic").textContent = language === "local" ? line.topicLocal : line.topic;
    button.querySelector(".tags").lang = code();
  });
}

const localChoice = document.querySelector('[data-language="local"]');
localChoice.textContent = talk.name;
localChoice.lang = spokenIn;
if (spokenIn === "en") localChoice.parentElement.hidden = true; // only one language to choose

document.querySelectorAll("[data-language]").forEach((choice) => {
  choice.addEventListener("click", () => {
    language = choice.dataset.language;
    document.querySelectorAll("[data-language]").forEach((other) => other.setAttribute("aria-pressed", other === choice));
    voice.pause();
    labelList();
    describe();
  });
});

readButton.addEventListener("click", () => {
  if (!voice.paused) {
    voice.pause();
    return;
  }
  audio.pause();
  voice.src = CASE.lines[selected].speech;
  voice.play().catch((error) => {
    // Pausing while it loads also rejects. Only a real failure is worth a message.
    if (error.name !== "AbortError") readButton.textContent = "Could not play it. Try again.";
  });
});
voice.addEventListener("play", () => (readButton.textContent = WORDS[language].stop));
voice.addEventListener("pause", () => (readButton.textContent = WORDS[language].hear));

CASE.lines.forEach((line, index) => {
  const button = make("button");
  button.type = "button";
  const said = make("span", "said", line.said);
  said.lang = spokenIn;
  const tags = make("span", "tags");
  tags.append(make("span", `verdict is-${line.verdict}`, VERDICTS[line.verdict].word), make("span", "topic", line.topic));
  button.append(make("span", "time", line.time), said, tags);
  button.addEventListener("click", () => {
    show(index);
    play(line, button);
    // On a phone the clause sits below the list, so bring it into view.
    if (window.matchMedia("(max-width: 920px)").matches) document.querySelector(".written").scrollIntoView();
  });
  const item = make("li");
  item.append(button);
  list.append(item);
});

for (const item of CASE.notFlagged) {
  const note = make("li", "", "Not flagged: ");
  const said = make("span", "", `“${item.said}” `);
  said.lang = spokenIn;
  note.append(said, item.why);
  byId("not-flagged").append(note);
}

for (const turn of CASE.transcript) {
  const item = make("li");
  const text = make("span", "turn-text", turn.text);
  text.lang = spokenIn;
  item.append(make("span", "time", turn.time), make("span", "who", turn.who), text);
  byId("transcript").append(item);
}

// Two promises can lead to the same question, which is worth asking only once.
const asked = new Set();
for (const line of CASE.lines.filter((each) => each.ask)) {
  if (asked.has(line.ask.local)) continue;
  asked.add(line.ask.local);
  const item = make("li");
  const local = make("p", "ask-local", line.ask.local);
  local.lang = spokenIn;
  item.append(local);
  if (line.ask.en !== line.ask.local) item.append(make("p", "ask-en", line.ask.en));
  byId("questions").append(item);
}

if (CASE.figures) {
  document.querySelectorAll("[data-figure]").forEach((slot) => (slot.textContent = CASE.figures[slot.dataset.figure]));
}

document.querySelectorAll(".listen").forEach((button) => {
  button.addEventListener("click", () => {
    show(headlineLine);
    play(CASE.lines[headlineLine], button);
  });
});

const reframe = () => CASE.lines[selected] && framePage(CASE.lines[selected]);
window.addEventListener("resize", reframe);
pageImages.forEach((image) => image.addEventListener("load", reframe));
show(selected);
