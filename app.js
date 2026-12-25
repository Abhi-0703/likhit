// The case: play a sentence from the recording and show what the policy says about it.
// Every fact comes from CASE, in case-data.js.
const audio = byId("audio");
const list = byId("said-list");
const pageWindow = byId("page-window");
const page = byId("page");
const pageImages = document.querySelectorAll(".page-image");
const marks = byId("marks");
const clock = byId("clock");

const headlineLine = Math.max(0, CASE.lines.findIndex((line) => line.type === "guaranteed_return"));
let selected = headlineLine;
let playing = null; // the button whose sentence is being heard
let from = 0;
let until = 0;

// Fetch the whole recording so that jumping to a sentence works on any host.
// If that is not possible (the page opened as a plain file), the path in the HTML is used.
fetch("media/pitch.mp3")
  .then((response) => (response.ok ? response.blob() : Promise.reject(response.status)))
  .then((blob) => {
    if (!playing) audio.src = URL.createObjectURL(blob);
  })
  .catch(() => {});

function setPlaying(button) {
  if (playing) playing.classList.remove("is-playing");
  playing = button;
  if (button) button.classList.add("is-playing");
  document.body.classList.toggle("is-sounding", Boolean(button));
  if (!button) clock.textContent = "00:00";
}

function play(line, button) {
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
  if (playing) clock.textContent = `00:${String(heard).padStart(2, "0")}`;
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
  selected = index;
  const line = CASE.lines[index];
  list.querySelectorAll("button").forEach((button, i) => button.setAttribute("aria-pressed", i === index));

  byId("verdict").textContent = VERDICTS[line.verdict].full;
  byId("verdict").className = `verdict is-${line.verdict}`;
  byId("headline").textContent = line.headline;
  byId("caption").textContent = line.caption;
  byId("how").textContent = line.how;
  byId("ask-box").hidden = !line.ask;
  byId("ask").textContent = line.ask ? line.ask.hi : "";
  byId("meaning").textContent = line.ask ? line.ask.en : "";
  framePage(line);
}

CASE.lines.forEach((line, index) => {
  const button = make("button");
  button.type = "button";
  const said = make("span", "said", line.said);
  said.lang = "hi";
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
  said.lang = "hi";
  note.append(said, item.why);
  byId("not-flagged").append(note);
}

for (const turn of CASE.transcript) {
  const item = make("li");
  const text = make("span", "turn-text", turn.text);
  text.lang = "hi";
  item.append(make("span", "time", turn.time), make("span", "who", turn.who), text);
  byId("transcript").append(item);
}

for (const line of CASE.lines.filter((each) => each.ask)) {
  const item = make("li");
  const hindi = make("p", "ask-hi", line.ask.hi);
  hindi.lang = "hi";
  item.append(hindi, make("p", "ask-en", line.ask.en));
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

const reframe = () => framePage(CASE.lines[selected]);
window.addEventListener("resize", reframe);
pageImages.forEach((image) => image.addEventListener("load", reframe));
show(selected);
