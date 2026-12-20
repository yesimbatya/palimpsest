// The build emits a dictionary in dependency order. Repeated evidence and
// Markdown lines share a table entry across dates. Only unpack runs in the desk.
export function pack(root) {
  const rows = [],
    index = new Map();
  function intern(value) {
    let row = value;
    if (Array.isArray(value)) row = ["a", ...value.map(intern)];
    else if (value !== null && typeof value === "object") {
      row = ["o"];
      for (const [key, child] of Object.entries(value))
        row.push(intern(key), intern(child));
    } else if (typeof value === "string" && value.includes("\n")) {
      row = ["s", ...value.split("\n").map(intern)];
    }
    const token = JSON.stringify(row);
    if (!index.has(token)) index.set(token, rows.push(row) - 1);
    return index.get(token);
  }
  intern(root);
  // A literal closing script tag terminates even an inert JSON script element.
  return JSON.stringify(rows)
    .replaceAll("<", "\\u003c")
    .replaceAll("\u2028", "\\u2028")
    .replaceAll("\u2029", "\\u2029");
}

// FNV-1a over JavaScript string units checks for accidental damage, not origin.
export function checksum(text) {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++)
    h = Math.imul(h ^ text.charCodeAt(i), 16777619);
  return h >>> 0;
}

export function unpack(text, expected) {
  function check(valid) {
    if (!valid) throw new Error("Invalid offline collection");
  }
  check(typeof text === "string" && checksum(text) === expected);
  const rows = JSON.parse(text),
    table = [];
  check(Array.isArray(rows) && rows.length > 0);
  function read(index) {
    check(Number.isInteger(index) && index >= 0 && index < table.length);
    return table[index];
  }
  function str(index) {
    const value = read(index);
    check(typeof value === "string");
    return value;
  }
  for (const row of rows) {
    if (!Array.isArray(row)) {
      check(row === null || typeof row !== "object");
      table.push(row);
    } else if (row[0] === "a") {
      table.push(Object.freeze(row.slice(1).map(read)));
    } else if (row[0] === "s") {
      // Only plain lines are valid here, never recursively joined strings.
      const lines = row.slice(1).map(str);
      check(lines.length > 1 && lines.every((line) => !line.includes("\n")));
      table.push(lines.join("\n"));
    } else {
      check(row[0] === "o" && row.length % 2 === 1);
      const pairs = [];
      for (let i = 1; i < row.length; i += 2)
        pairs.push([str(row[i]), read(row[i + 1])]);
      // fromEntries treats even "__proto__" as data.
      const record = Object.fromEntries(pairs);
      check(Object.keys(record).length === pairs.length);
      table.push(Object.freeze(record));
    }
  }
  return table[table.length - 1];
}
