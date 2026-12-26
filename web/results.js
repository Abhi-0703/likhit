// Draw the tables on the results page from results-data.js.
const of = (part, whole) => `${part} of ${whole}`;

// `rows` are [name, how to read one column's counts].
function table(id, columns, rows) {
  const head = make("tr");
  head.append(make("td"), ...columns.map((column) => {
    const cell = make("th", "", column.label);
    cell.scope = "col";
    return cell;
  }));
  const body = rows.map(([name, read]) => {
    const line = make("tr");
    const title = make("th", "", name);
    title.scope = "row";
    line.append(title, ...columns.map((column) => make("td", "", read(column))));
    return line;
  });
  byId(id).append(head, ...body);
}

const rightVerdict = ["Promises with the right verdict", (r) => of(r.claims_correct, r.claims)];
const wrongly = ["Wrong accusations", (r) => String(r.false_contradicted)];

table("unseen", RESULTS.unseen, [
  ["Conversations", (r) => String(r.cases)],
  ["Promises found", (r) => of(r.claims_found, r.claims)],
  rightVerdict,
  ["False promises caught", (r) => of(r.contradictions_caught, r.contradictions)],
  ["“Contradicted” that was right", (r) => of(r.said_contradicted - r.false_contradicted, r.said_contradicted)],
  ["Traps left alone", (r) => of(r.traps_left_alone, r.traps)],
  ["Buyer’s lines taken as the seller’s", (r) => of(r.buyer_lines_blamed_on_seller, r.buyer_lines)],
]);

table("noise", RESULTS.noise, [rightVerdict, wrongly, ["Findings nobody asked for", (r) => String(r.extra_findings)]]);

table("judges", RESULTS.judges, [
  rightVerdict,
  ["False promises caught", (r) => of(r.contradictions_caught, r.contradictions)],
  wrongly,
]);

byId("judge-note").textContent =
  `The same 20 insurance talks. Plain code settles the numbers in all three; only the judge of the other ${RESULTS.judged} promises changes.`;
