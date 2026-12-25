// The evidence pack: the same findings as the case page, laid out to print or send.
function hindi(tag, className, text) {
  const element = make(tag, className, text);
  element.lang = "hi";
  return element;
}

function finding(line) {
  const item = make("li");
  item.append(
    make("p", `verdict is-${line.verdict}`, `${VERDICTS[line.verdict].full}: ${line.topic}`),
    make("p", "label", `Said at ${line.time} in the recording`),
    hindi("p", "said", `“${line.said}”`),
    make("p", "label", line.caption),
    // The policy schedule is a table, so put each of its rows on its own line.
    ...line.passages.map((text) => make("blockquote", "", text.replace(/ ;\s*/g, "\n").trim())),
    make("p", "small-print", `${line.headline} ${line.how}.`),
  );
  return item;
}

byId("lead").textContent = `What ${CASE.buyer} was told, beside what the policy says.`;

for (const line of CASE.lines) {
  byId(line.verdict === "written" ? "written" : "problems").append(finding(line));
  if (line.ask) {
    const item = make("li");
    item.append(hindi("p", "ask-hi", line.ask.hi), make("p", "ask-en", line.ask.en));
    byId("questions").append(item);
  }
}

byId("letter").textContent = CASE.complaint;
byId("rules").textContent = CASE.rules.name;
byId("rules").href = CASE.rules.url;

for (const [name, fingerprint] of Object.entries(CASE.files)) {
  byId("files").append(make("dt", "", name), make("dd", "", fingerprint));
}

byId("print").addEventListener("click", () => window.print());
byId("copy").addEventListener("click", () => {
  navigator.clipboard
    .writeText(byId("letter").innerText)
    .then(() => (byId("copied").textContent = "Copied."))
    .catch(() => (byId("copied").textContent = "Copying is blocked here. Select the text and copy it."));
});
