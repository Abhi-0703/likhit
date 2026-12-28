// "Put it in writing": the things that are not clearly in the paper, for the seller to sign.
// It shows the prepared case, your own case (?id=...), or what was heard live (?from=live).
const asked = new URLSearchParams(location.search);

// Your language, then English. An English talk says each thing once.
const both = (mine, english) => [...new Set([mine, english])].join(" / ");

function fill(lines, language) {
  const words = TALK[language].slip;
  byId("title").textContent = words.title;
  byId("lead").textContent = words.lead;
  byId("title").lang = byId("lead").lang = language;
  document.querySelectorAll("[data-field]").forEach((label, i) => (label.textContent = both(words.fields[i], label.dataset.field)));
  document.querySelectorAll("[data-english]").forEach((line) => (line.hidden = language === "en"));
  const list = byId("promises");
  // What the paper already says needs no signature, and each thing is asked once.
  const wanted = lines.filter((line, n) => line.verdict !== "written" && lines.findIndex((l) => l.said === line.said) === n);
  for (const line of wanted) {
    const item = make("li");
    const said = make("p", "said", `“${line.said}”`);
    said.lang = language;
    item.append(make("p", "label", [...new Set([line.topicLocal, line.topic])].join(" · ")), said,
      make("p", "tick", `☐ ${both(words.yes, "Yes, true")}     ☐ ${both(words.no, "No")}`));
    list.append(item);
  }
  byId("nothing").hidden = wanted.length > 0;
  byId("signing").hidden = byId("share").hidden = byId("print").hidden = wanted.length === 0;

  const message = [both(words.title, "Please put it in writing"), "",
    ...wanted.map((line, n) => `${n + 1}. “${line.said}”`), "",
    both(words.question, "Is all of this true? Please reply in writing.")].join("\n");
  byId("share").onclick = () => {
    // The phone's own share sheet (WhatsApp, SMS, email), or the clipboard where there is none.
    const sending = navigator.share ? navigator.share({ text: message }) : navigator.clipboard.writeText(message);
    sending.then(() => (byId("share-note").textContent = navigator.share ? "" : "Copied. Paste it into a message."))
      .catch(() => {});
  };
}

byId("print").addEventListener("click", () => window.print());

if (asked.get("from") === "live") {
  byId("back").href = "live.html";
  byId("from").textContent = "Heard live by Likhit. It cannot tell voices apart, so strike out anything you said yourself.";
  const heard = JSON.parse(sessionStorage.getItem("likhit_slip") || "{}");
  fill(heard.lines || [], heard.language || "hi");
} else if (asked.get("id")) {
  const id = asked.get("id");
  byId("back").href = `case.html?id=${encodeURIComponent(id)}`;
  fetch(`v1/cases/${encodeURIComponent(id)}`)
    .then((response) => response.json())
    .then((reply) => {
      if (!reply.data) throw new Error("not ready");
      fill(reply.data.lines, reply.data.language);
    })
    .catch(() => (byId("from").textContent = "That case is not available. It may have been deleted."));
} else {
  byId("from").textContent = "From the made-up example.";
  fill(CASE.lines, CASE.language);
}
