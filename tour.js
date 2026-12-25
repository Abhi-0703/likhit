// A short guided tour: each step picks a promise, scrolls to the right place and says one thing.
(() => {
  const tour = byId("tour");
  const find = (type) => CASE.lines.findIndex((line) => line.type === type);
  const figures = CASE.figures;

  const steps = [
    { type: "guaranteed_return", at: "#case", sound: true,
      text: () => `Listen. The seller promises ${figures.told}% guaranteed, every year.` },
    { type: "guaranteed_return", at: ".written",
      text: () => `Now the paper. ${figures.paid} goes in and ${figures.back} is guaranteed back after ${figures.termYears} years: about ${figures.rate}% a year.` },
    { type: "product_nature", at: ".written", text: (line) => `“Just like an FD.” ${line.headline}` },
    { type: "withdrawal", at: ".written", text: (line) => `“Take it out any time.” ${line.headline}` },
    { at: "#take", text: () => "Before signing, she has a question for each problem. After signing, there is a complaint draft." },
  ].filter((step) => !step.type || (find(step.type) >= 0 && figures));

  let current = 0;

  function go(number) {
    current = number;
    const step = steps[current];
    const index = step.type ? find(step.type) : -1;
    if (index >= 0) show(index);
    audio.pause();
    if (step.sound) play(CASE.lines[index], null);

    byId("tour-count").textContent = `${current + 1} of ${steps.length}`;
    byId("tour-text").textContent = step.text(CASE.lines[index]);
    byId("tour-back").disabled = current === 0;
    byId("tour-next").textContent = current === steps.length - 1 ? "Finish" : "Next";
    document.querySelector(step.at).scrollIntoView({ block: "start" });
  }

  function close() {
    tour.hidden = true;
    audio.pause();
    document.body.classList.remove("is-touring");
  }

  byId("tour-start").addEventListener("click", () => {
    tour.hidden = false;
    document.body.classList.add("is-touring");
    go(0);
    byId("tour-next").focus({ preventScroll: true });
  });
  byId("tour-next").addEventListener("click", () => (current === steps.length - 1 ? close() : go(current + 1)));
  byId("tour-back").addEventListener("click", () => go(current - 1));
  byId("tour-close").addEventListener("click", close);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !tour.hidden) close();
  });
})();
