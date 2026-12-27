// Your own case: wait for the server to finish, then show it with the same code as the example (app.js).
const id = new URLSearchParams(location.search).get("id") || "";
const address = `v1/cases/${encodeURIComponent(id)}`;
const problem = byId("problem");

function give_up(message) {
  byId("waiting").hidden = false;
  byId("waiting-title").textContent = "That Did Not Work";
  byId("step").textContent = message;
  byId("patience").textContent = "";
  const back = make("a", "link", "Start again");
  back.href = "check.html";
  byId("patience").append(back);
}

// Ask every two seconds until the case is ready.
async function wait() {
  let reply;
  try {
    const response = await fetch(address);
    reply = await response.json();
    if (!response.ok) return give_up(reply.error.message);
  } catch {
    byId("step").textContent = "The server is not answering. Trying again…";
    return void setTimeout(wait, 4000);
  }
  if (reply.status === "failed") return give_up(reply.error);
  if (reply.status !== "done") {
    byId("step").textContent = reply.step;
    return void setTimeout(wait, 2000);
  }
  show_case(reply.data);
}

function show_case(data) {
  window.CASE = data; // app.js reads this
  byId("waiting").hidden = true;
  byId("result").hidden = false;

  const count = data.lines.length;
  byId("count").textContent = count ? `${count} ${count === 1 ? "Thing" : "Things"} You Were Told` : "No Promise Found";
  if (!count) {
    byId("count-note").textContent =
      "Likhit heard no promise about money, returns, fees or cover. If that is wrong, check who said what below.";
    document.querySelector(".case-grid").hidden = true;
    byId("take").hidden = true;
  }
  byId("memory-banner").hidden = data.source !== "memory";
  byId("money").hidden = !data.figures;
  byId("evidence").href = `evidence.html?id=${encodeURIComponent(id)}`;
  byId("slip").href = `slip.html?id=${encodeURIComponent(id)}`;

  const script = make("script");
  script.src = "app.js";
  script.addEventListener("load", () => who_said_what(data));
  document.body.append(script);
}

// A tick box beside each sentence: did the seller say it?
function who_said_what(data) {
  if (data.source === "memory") return void (byId("who").hidden = true);
  const boxes = [...byId("transcript").children].map((item, i) => {
    const box = make("input");
    box.type = "checkbox";
    box.checked = data.transcript[i].who === "Seller";
    box.value = data.transcript[i].id;
    const label = make("label", "who");
    label.append(box, "Seller");
    item.querySelector(".who").replaceWith(label);
    return box;
  });
  const again = byId("again");
  const before = boxes.map((box) => box.checked);
  byId("transcript").addEventListener("change", () => {
    again.disabled = boxes.every((box, i) => box.checked === before[i]);
  });
  again.addEventListener("click", async () => {
    again.disabled = true;
    const chosen = boxes.filter((box) => box.checked).map((box) => Number(box.value));
    const response = await fetch(`${address}/roles`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ seller_lines: chosen }),
    });
    if (response.ok) location.reload();
    else problem.textContent = (await response.json()).error.message;
  });
}

// Deleting cannot be undone, so it takes two presses.
byId("delete").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  if (!button.dataset.sure) {
    button.dataset.sure = "yes";
    button.textContent = "Press again to delete everything";
    return;
  }
  const response = await fetch(address, { method: "DELETE" });
  if (response.ok) location.href = "check.html";
  else problem.textContent = "Could not delete. It may be gone already.";
});

wait();
