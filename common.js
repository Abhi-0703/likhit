// Small helpers used by both pages.
const VERDICTS = {
  written: { word: "Written", full: "Written in the policy" },
  contradicted: { word: "Contradicted", full: "Contradicted by the policy" },
  not_found: { word: "Not found", full: "Not found in the policy" },
  unclear: { word: "Unclear", full: "Unclear" },
};

const byId = (id) => document.getElementById(id);

// Where the hosted server lives. The static copy of the site sends people there.
const HOSTED = "https://likhit-mvvc.onrender.com/";

// The hosted server sleeps when nobody is using it, and takes about a minute to wake. To ask whether
// it is up, we ask it for a picture: that needs no permission from the other site, and it arrives only
// if our server answers, never for the host's own error or waiting page. The number stops the browser
// answering from its cache.
const serverPicture = () => `${HOSTED}img/scene.jpg?${Date.now()}`;

// Start waking it as soon as someone opens the public site, so it is ready by the time they need it.
if (location.hostname.endsWith("github.io")) new Image().src = serverPicture();

// The public copy of the site has no server. Wait here until the hosted one answers, then go there.
// Going straight there can land a visitor on the host's error page while it is still waking.
function goToServer() {
  const page = HOSTED + location.pathname.split("/").pop() + location.hash;
  const note = byId("offline");
  const started = Date.now();
  const seconds = make("span");
  seconds.setAttribute("aria-hidden", "true"); // a screen reader should not read out every second
  const say = (...parts) => {
    note.replaceChildren(...parts);
    note.hidden = false;
  };

  // A server that is already awake answers at once, so wait a moment before saying anything.
  const notice = setTimeout(() => {
    note.setAttribute("role", "status");
    say("Waking the server. This takes about a minute, and the page will move on by itself. ", seconds);
  }, 800);
  const clock = setInterval(() => { seconds.textContent = `${Math.round((Date.now() - started) / 1000)} s`; }, 1000);

  const giveUp = () => {
    clearTimeout(notice);
    clearInterval(clock);
    const example = make("a", "link", "The example case");
    example.href = "index.html";
    say("The server is not answering. Please try again in a few minutes. ", example, " works without it.");
  };

  const ask = () => {
    const picture = new Image();
    let over = false; // each question is followed up once: by its error, or by running out of time
    const again = () => {
      if (over) return;
      over = true;
      clearTimeout(patience);
      if (Date.now() - started < 180_000) setTimeout(ask, 3000);
      else giveUp();
    };
    const patience = setTimeout(again, 30_000);
    picture.onload = () => location.replace(page);
    picture.onerror = again;
    picture.src = serverPicture();
  };
  ask();
}

// Show the part of a page that needs our server, or go to the one that has it, or say it cannot be used.
function needServer() {
  fetch("health")
    .then((response) => response.json())
    .then((reply) => {
      if (!reply.ok) throw new Error();
      byId("online").hidden = false;
      // A public server limits each visitor, so say how many are left before anything is sent.
      if (reply.left !== null) byId("online").prepend(make("p", "hint", `Checks left for you today: ${reply.left}.`));
    })
    .catch(() => {
      // No server here. Use the one that has it (unless this is that one).
      if (HOSTED && !HOSTED.startsWith(location.origin)) return goToServer();
      byId("offline").hidden = false;
    });
}

// Phone photos are large, so make them smaller before sending. A PDF is sent as it is.
async function smaller(file) {
  if (!file.type.startsWith("image/")) return file;
  try {
    const photo = await createImageBitmap(file); // turns it the right way up
    const scale = Math.min(1, 1800 / Math.max(photo.width, photo.height));
    const canvas = Object.assign(document.createElement("canvas"),
      { width: Math.round(photo.width * scale), height: Math.round(photo.height * scale) });
    canvas.getContext("2d").drawImage(photo, 0, 0, canvas.width, canvas.height);
    return await new Promise((done) => canvas.toBlob((blob) => done(blob || file), "image/jpeg", 0.85));
  } catch {
    return file; // the server will say what is wrong with it
  }
}

// Put the chosen document, a PDF or photos of its pages, into a form that is about to be sent.
async function addDocument(body, files) {
  for (const file of files) body.append("document", await smaller(file), file.name);
}

// Make an element. Text is set as text, never as HTML, so nothing in a document can run as code.
function make(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}
