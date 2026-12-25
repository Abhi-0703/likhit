// Small helpers used by both pages.
const VERDICTS = {
  written: { word: "Written", full: "Written in the policy" },
  contradicted: { word: "Contradicted", full: "Contradicted by the policy" },
  not_found: { word: "Not found", full: "Not found in the policy" },
  unclear: { word: "Unclear", full: "Unclear" },
};

const byId = (id) => document.getElementById(id);

// Make an element. Text is set as text, never as HTML, so nothing in a document can run as code.
function make(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}
