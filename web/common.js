// Small helpers used by both pages.
const VERDICTS = {
  written: { word: "Written", full: "Written in the policy" },
  contradicted: { word: "Contradicted", full: "Contradicted by the policy" },
  not_found: { word: "Not found", full: "Not found in the policy" },
  unclear: { word: "Unclear", full: "Unclear" },
};

const byId = (id) => document.getElementById(id);

// Where the hosted server lives. The static copy of the site points people there.
const HOSTED = "";

// Show the part of a page that needs our server: the access code box, the page itself, or why not.
function needServer() {
  fetch("health")
    .then((response) => response.json())
    .then((reply) => {
      if (!reply.ok) throw new Error();
      byId(reply.locked ? "locked" : "online").hidden = false;
    })
    .catch(() => {
      byId("offline").hidden = false;
      if (!HOSTED) return;
      const link = make("a", "link", "Use the hosted checker. It can take a minute to wake.");
      link.href = HOSTED + location.pathname.split("/").pop() + location.hash;
      byId("offline").append(" ", link);
    });

  byId("locked").addEventListener("submit", async (event) => {
    event.preventDefault();
    const response = await fetch("v1/unlock", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: byId("code").value }),
    });
    if (!response.ok) return void (byId("locked-problem").textContent = (await response.json()).error.message);
    byId("locked").hidden = true;
    byId("online").hidden = false;
  });
}

// Make an element. Text is set as text, never as HTML, so nothing in a document can run as code.
function make(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}
