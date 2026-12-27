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

// Make an element. Text is set as text, never as HTML, so nothing in a document can run as code.
function make(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}
