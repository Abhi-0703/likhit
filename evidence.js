// The evidence pack: the same findings as the case page, laid out to print or send.
// It shows the prepared case, or your own when the address ends with ?id=...
function inTalk(language, tag, className, text) {
  const element = make(tag, className, text);
  element.lang = language;
  return element;
}

function finding(line, data) {
  const item = make("li");
  item.append(
    make("p", `verdict is-${line.verdict}`, `${VERDICTS[line.verdict].full.replace("policy", data.paper)}: ${line.topic}`),
    make("p", "label", data.source === "memory" ? "From memory, not from a recording" : `Said at ${line.time} in the recording`),
    inTalk(data.language, "p", "said", `“${line.said}”`),
    make("p", "label", line.caption),
    // The policy schedule is a table, so put each of its rows on its own line.
    ...line.passages.map((text) => make("blockquote", "", text.replace(/ ;\s*/g, "\n").trim())),
    make("p", "small-print", `${line.headline} ${line.how}.`),
  );
  return item;
}

function fill(data) {
  byId("lead").textContent = `What ${data.id ? "you were" : `${data.buyer} was`} told, beside what the ${data.paper} says.`;
  document.querySelectorAll("[data-paper]").forEach((slot) => (slot.textContent = data.paper));

  const asked = new Set(); // the same question is listed once
  for (const line of data.lines) {
    byId(line.verdict === "written" ? "written" : "problems").append(finding(line, data));
    if (line.ask && !asked.has(line.ask.local)) {
      asked.add(line.ask.local);
      const item = make("li");
      item.append(inTalk(data.language, "p", "ask-local", line.ask.local));
      if (line.ask.en !== line.ask.local) item.append(make("p", "ask-en", line.ask.en));
      byId("questions").append(item);
    }
  }

  byId("letter").textContent = data.complaint;
  byId("complaint").hidden = !data.lines.some((line) => line.verdict === "contradicted");
  byId("rules-line").hidden = !data.rules;
  if (data.rules) {
    byId("rules").textContent = data.rules.name;
    byId("rules").href = data.rules.url;
  }

  for (const [name, fingerprint] of Object.entries(data.files)) {
    byId("files").append(make("dt", "", name), make("dd", "", fingerprint));
  }
}

const own = new URLSearchParams(location.search).get("id");
if (own) {
  byId("back").href = `case.html?id=${encodeURIComponent(own)}`;
  byId("made-up").textContent =
    "Made from your own files. This is not legal or financial advice. Check every line against your recording and document before using it.";
  fetch(`v1/cases/${encodeURIComponent(own)}`)
    .then((response) => response.json())
    .then((reply) => {
      if (!reply.data) throw new Error("not ready");
      fill(reply.data);
    })
    .catch(() => (byId("lead").textContent = "That case is not available. It may have been deleted."));
} else {
  fill(CASE);
}

byId("print").addEventListener("click", () => window.print());
byId("copy").addEventListener("click", () => {
  navigator.clipboard
    .writeText(byId("letter").innerText)
    .then(() => (byId("copied").textContent = "Copied."))
    .catch(() => (byId("copied").textContent = "Copying is blocked here. Select the text and copy it."));
});
