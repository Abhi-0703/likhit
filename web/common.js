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

// Show the part of a page that needs our server, or say why it cannot be used.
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
      // No server here. Go to the same page on the one that has it (unless this is that one).
      if (HOSTED && !HOSTED.startsWith(location.origin)) {
        return location.replace(HOSTED + location.pathname.split("/").pop() + location.hash);
      }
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
