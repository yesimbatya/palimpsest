#!/usr/bin/env node
// Run with Node 24. Only the shared scanner interprets Companyfacts.
import {
  constants, openSync, fstatSync, readSync, closeSync, readdirSync, lstatSync,
  writeFileSync, fsyncSync, linkSync, unlinkSync,
} from "node:fs";
import { dirname, join, parse, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { createHash, randomUUID } from "node:crypto";

const usage = "node scripts/run-scan.mjs --input DIR --output NEW.md [--since YYYY-MM-DD]";
const limit = 25 * 1024 ** 2;
class UserError extends Error {}
const byText = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
const count = (n, label) => n + " " + label + (n === 1 ? "" : "s");

function options(args) {
  const result = {};
  while (args.length) {
    const arg = args.shift(), value = args.shift();
    if (!["--input", "--output", "--since"].includes(arg) ||
        !value || value.startsWith("--") || arg in result) throw new UserError(usage);
    result[arg] = value;
  }
  const { "--input": input, "--output": output, "--since": since } = result;
  if (!input || !output || !/\.md$/i.test(output)) throw new UserError(usage);
  if (since !== undefined &&
      (!/^[1-9]\d{3}-\d\d-\d\d$/.test(since) || !Number.isFinite(Date.parse(since)) ||
       new Date(since).toISOString().slice(0, 10) !== since))
    throw new UserError("Use a real calendar day in YYYY-MM-DD format.");
  return { input: resolve(input), output: resolve(output), since };
}

// Operate only in a private directory. Check every directory component, and
// guard the opened leaf separately so linked JSON files cannot be followed.
function checkDirectory(path) {
  let part = parse(path).root;
  for (const component of path.slice(part.length).split(sep).filter(Boolean)) {
    part = join(part, component);
    if (!lstatSync(part).isDirectory())
      throw new UserError("Choose real directories without symbolic links.");
  }
}

function readSource(path, number, scanner) {
  const item = { number, hash: "", error: "" };
  function reject(message) {
    item.error = message;
    return item;
  }
  let bytes;
  try {
    const file = lstatSync(path);
    if (!file.isFile() || file.nlink !== 1) return reject("Expected a regular file with no links");
    const fd = openSync(path, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
    try {
      const info = fstatSync(fd);
      if (!info.isFile() || info.ino !== file.ino || info.dev !== file.dev || info.nlink !== 1)
        return reject("File changed before reading");
      if (info.size > limit) return reject("Over 25 MiB");
      bytes = Buffer.alloc(info.size);
      let offset = 0;
      while (offset < bytes.length) {
        const n = readSync(fd, bytes, offset, bytes.length - offset);
        if (!n) return reject("File changed during read");
        offset += n;
      }
      const end = fstatSync(fd);
      if (end.size !== info.size || end.ctimeMs !== info.ctimeMs) return reject("File changed during read");
    } finally {
      closeSync(fd);
    }
  } catch {
    return reject("Unable to read file");
  }
  item.hash = createHash("sha256").update(bytes).digest("hex");
  let company;
  try {
    company = scanner.parseCompany(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
  } catch {
    return reject("Invalid JSON, encoding or unsupported document");
  }
  try {
    item.result = scanner.scan(company);
    item.hints = scanner.handoffs(company);
  } catch {
    return reject("Unsupported or invalid Companyfacts");
  }
  if (!item.result.rows.length) reject("No eligible pair");
  return item;
}

function summarize(inputs, since) {
  const issuers = new Map();
  for (const { result } of inputs) {
    if (result) issuers.set(result.cik, (issuers.get(result.cik) ?? 0) + 1);
  }
  let matched = 0;
  const changes = [];
  const hints = [];
  for (const item of inputs) {
    const { result } = item;
    if (result && issuers.get(result.cik) > 1) item.error = "Duplicate issuer";
    if (!item.error || item.error === "No eligible pair") {
      for (const h of item.hints) {
        if (!since || h.next_filed >= since) hints.push({ item, h });
      }
    }
    if (item.error) continue;
    const rows = result.rows.filter((r) => !since || r.next_filed >= since);
    const changed = rows.filter((r) => r.changed);
    item.matched = rows.length;
    item.changed = changed.length;
    matched += rows.length;
    for (const row of changed) changes.push({ item, row, impact: magnitude(row) });
  }
  return { inputs, since, matched, hints, changes: changes.sort(priority),
    partial: inputs.some((x) => x.error || x.result?.conflicts) };
}

// |prior - original| / |original| ranked exactly. No binary rounding.
// The original may be zero, in which case there is no ratio to rank.
function magnitude({ original, prior }) {
  const values = [original, prior].map((v) => v.split("."));
  const scale = Math.max(...values.map(([, fraction = ""]) => fraction.length));
  const [a, b] = values.map(([n, f = ""]) => BigInt(n + f.padEnd(scale, "0")));
  const abs = (v) => (v < 0n ? -v : v);
  return [abs(a - b), abs(a)];
}

function priority(a, b) {
  const [x, u] = a.impact, [y, v] = b.impact;
  const r = a.row, s = b.row;
  return Number(s.reversal) - Number(r.reversal) ||
    byText(y * u, x * v) || byText(s.next_filed, r.next_filed) ||
    byText(r.cik, s.cik) || byText(r.concept, s.concept) || byText(r.unit, s.unit) ||
    byText(r.start, s.start) || byText(r.end, s.end);
}

function reason(row) {
  if (row.reversal) return "Direction reversal";
  if (!row.mixed || !row.revised) return "Check base";
  return "Revised comparison";
}

function issuer(r) {
  if (!r) return "—";
  // Omit untrusted markup rather than silently changing a company name.
  const name = r.entityName.normalize("NFKC");
  const safe = /^[\p{L}\p{N} &,.'()-]{1,130}$/u.test(name);
  return (safe ? "`" + name + "` · " : "") + "CIK " + r.cik;
}

function amount(v) {
  const [whole, fraction] = v.split(".");
  return whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",") + (fraction ? "." + fraction : "");
}

function report({ inputs, since, matched, hints, changes, partial }, scanner) {
  const eligible = inputs.filter((x) => !x.error).length;
  const flips = changes.filter((x) => x.row.reversal).length;
  // Stable insertion order ranks each pair by its highest-priority change.
  const groups = Map.groupBy(changes, ({ row }) => [row.cik, row.accn, row.next_accn].join("/"));
  const tags = new Set(changes.map((x) => x.row.concept));
  const lines = [
    "# Annual filing review" + (partial ? " · incomplete" : ""), "",
    "**" + count(matched, "comparison") + " · " + changes.length + " changed · " +
      (matched - changes.length) + " unchanged · " + count(flips, "direction reversal") + "**", "",
    eligible + " of " + inputs.length + " files contributed eligible annual pairs. " +
      count(groups.size, "filing pair") + " with changes. " +
      (since ? "Second filings on or after " + since + "." : "All available second filing dates."),
    "",
    "A counted change means the same US GAAP tag, unit and period carried a different amount in a later 10-K. " +
      "Inspect both filings for changes in scope, splits, rounding or tagging before updating a model.",
    "",
  ];
  if (partial) lines.push("**Review coverage before relying on these counts.** Some inputs or conflicting observations were excluded.", "");
  if (!matched) lines.push("No comparisons in this filing window. Check the file list and cutoff.", "");
  else if (!changes.length) lines.push("No numeric revisions among matched amounts. Coverage is limited to supported tags.", "");
  else lines.push("## Read first", "",
    "Direction reversals lead. Within each group, a zero original comes first, then larger absolute revisions relative to the original. " +
    "Growth reads left to right, first against the original amount and then against the later basis. A dash indicates unavailable growth. A filing pair can have several changed tags.", "");
  const link = (r, later) => {
    const accn = later ? r.next_accn : r.accn;
    const filed = later ? r.next_filed : r.filed;
    return "[" + filed + "](" + scanner.filing(r.cik, accn) + ")";
  };
  let i = 0;
  for (const group of groups.values()) {
    const { item, row: r } = group[0];
    const filings = link(r, false) + " / " + link(r, true);
    if (++i <= 8) {
      lines.push("### " + i + ". " + issuer(item.result) + " · File " + item.number, "",
        "Prior year " + r.start + " to " + r.end + " · Next year " + r.next_start + " to " +
          r.next_end + " · Original and later filings " + filings, "",
        "| Metric | Unit | Original | Later basis | Next year | Growth | Review |",
        "|---|---|---:|---:|---:|---|---|");
      for (const { row: x } of group) {
        // Different duration tags can share year ends without sharing start dates.
        const start = x.start !== r.start ? " (from " + x.start + ")" : "";
        lines.push("| " + scanner.labels[x.concept] + start + " | " + x.unit + " | " +
          amount(x.original) + " | " + amount(x.prior) + " | " + amount(x.current) + " | " +
          (x.mixed ?? "—") + " → " + (x.revised ?? "—") + " | " + reason(x) + " |");
      }
      lines.push("");
    } else {
      if (i === 9) lines.push("## Other changes (" + (groups.size - 8) + ")", "",
        "| File | Prior year | Next year | Changed tags | 10-K filings |",
        "|---|---|---|---|---|");
      const amounts = group.map(({ row: x }) =>
        scanner.labels[x.concept] + " " + x.unit + (x.start !== r.start ? " from " + x.start : "") + " · " +
        amount(x.original) + " → " + amount(x.prior) + ", now " + amount(x.current) +
        " (" + (x.mixed ?? "—") + " → " + (x.revised ?? "—") + ")").join(" / ");
      lines.push("| " + item.number + " | " + r.start + " to " + r.end + " | " +
        r.next_start + " to " + r.next_end + " | " + amounts + " | " + filings + " |");
    }
  }
  if (hints.length) {
    lines.push("", "## Review revenue tags manually", "",
      "These labels differ across reports. Check definitions and scope before comparing. " +
      "These reading hints contribute no amounts or growth rates to the counts above.", "");
    for (const { item, h } of hints) {
      const id = item.result.cik;
      lines.push("- " + issuer(item.result) + " · " + h.start + " to " + h.end +
        " · `" + h.from + "` → `" + h.to + "` · [Original](" +
        scanner.filing(id, h.accn) + ") / [Filed " + h.next_filed + "](" +
        scanner.filing(id, h.next_accn) + ")");
    }
  }
  lines.push("", "## Coverage", "",
    "Filing and exclusion counts cover the full input. Compared and changed counts apply the filing window. " +
    "Ignored includes out-of-scope observations such as quarterly reports. Skipped counts incomplete or unpaired comparisons.", "",
    "| File | Issuer and CIK | 10-Ks | Ignored | Skipped | Conflicts | Compared | Changed | Status |",
    "|---|---|---:|---:|---:|---:|---:|---:|---|");
  for (const x of inputs) {
    const r = x.result;
    lines.push("| " + [x.number, issuer(r), r?.filings, r?.ignored, r?.skipped, r?.conflicts,
      x.matched, x.changed, x.error || (r?.conflicts ? "Conflicts excluded" : "Scanned")]
      .map((v) => v ?? "—").join(" | ") + " |");
  }
  if (tags.size) {
    lines.push("", "### US GAAP tags in this report", "");
    for (const concept of tags) lines.push("- " + scanner.labels[concept] + " · `" + concept + "`");
  }
  lines.push("", "### Input fingerprints", "",
    "File numbers follow the sorted JSON filenames. SHA-256 identifies the bytes read locally. " +
    "File names and paths are omitted. These digests do not establish authenticity.", "");
  for (const item of inputs) lines.push("- " + item.number + " · " + (item.hash || "—"));
  return lines.join("\n") + "\n";
}

// Publish the complete report via an exclusive hard link. Never replace a path.
function publish(output, text) {
  const tmp = join(dirname(output), ".review-" + randomUUID());
  const fd = openSync(tmp, "wx", 0o600);
  try {
    try {
      writeFileSync(fd, text, "utf8");
      fsyncSync(fd);
    } finally {
      closeSync(fd);
    }
    linkSync(tmp, output);
  } finally {
    unlinkSync(tmp);
  }
}

async function main(args) {
  if (args.length === 1 && args[0] === "--help") {
    console.log(usage);
    return 0;
  }
  const { input, output, since } = options([...args]);
  if (!constants.O_NOFOLLOW) throw new UserError("Requires a local filesystem with no-follow support.");
  checkDirectory(input);
  checkDirectory(dirname(output));
  if (lstatSync(output, { throwIfNoEntry: false })) throw new UserError("Choose a new Markdown destination.");
  const names = readdirSync(input).filter((name) => /\.json$/i.test(name)).sort();
  if (!names.length) throw new UserError("No JSON files found in the input folder.");
  const { build } = await import("../web/node_modules/esbuild/lib/main.js");
  const artifact = await build({
    stdin: {
      contents: 'export * from "./scan"; export { handoffs } from "./handoffs";',
      resolveDir: fileURLToPath(new URL("../web/app/", import.meta.url)),
      loader: "ts",
    },
    bundle: true, format: "esm", write: false, logLevel: "silent",
  });
  const scanner = await import("data:text/javascript;base64," + Buffer.from(artifact.outputFiles[0].contents).toString("base64"));
  const inputs = names.map((name, index) => readSource(join(input, name), index + 1, scanner));
  const summary = summarize(inputs, since);
  publish(output, report(summary, scanner));
  console.log(summary.partial ? "Partial report written. Check coverage." : "Report written.");
  return summary.partial ? 2 : 0;
}

try {
  process.exitCode = await main(process.argv.slice(2));
} catch (e) {
  console.error(e instanceof UserError ? e.message :
    e?.code === "ERR_MODULE_NOT_FOUND" ? "Install locked dependencies with (cd web && npm ci)." :
    "Cannot complete scan. Check accessible local folders, a new output path, and the scanner installation.");
  process.exitCode = 1;
}
