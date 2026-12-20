// Portable, private demonstration. Both clients render the same React desk.
import { build, transform } from "esbuild";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { deepStrictEqual } from "node:assert";
import { pack, unpack, checksum } from "./codec.mjs";

const here = (path) => new URL(path, import.meta.url);
const read = (path, encoding = "utf8") => readFileSync(here(path), encoding);

function licenses() {
  const packages = ["react", "react-dom", "scheduler", "lucide-react"];
  return [
    ...packages.map((n) => n + "\n\n" + read("node_modules/" + n + "/LICENSE")),
    ...["dm-mono", "dm-sans", "lora"].map(
      (n) => n + "\n\n" + read("public/fonts/" + n + ".txt"),
    ),
  ].join("\n\n");
}

async function styles() {
  const css =
    read("app/style.css") +
    "\n" +
    (existsSync(here("app/workbench.css")) ? read("app/workbench.css") : "") +
    "\n" +
    read("app/annual.css");
  const { code } = await transform(css, { loader: "css", minify: true });
  return code.replaceAll(
    /\/fonts\/(\w+)\.woff2/g,
    (_, name) =>
      "data:font/woff2;base64," +
      read("public/fonts/" + name + ".woff2", "base64"),
  );
}

async function script(expected) {
  const { outputFiles } = await build({
    stdin: {
      contents: `
        import {createRoot} from 'react-dom/client';
        import Desk from './app/Desk';
        import {unpack} from './codec.mjs';
        const root = document.getElementById('root');
        function failed() {
          const fallback = document.getElementById('cannot-open');
          root.replaceChildren(fallback.content.cloneNode(true));
        }
        try {
          const bundle = unpack(document.getElementById('cases').textContent, ${expected});
          if (!Array.isArray(bundle.latest?.findings)) throw Error('Missing collection');
          createRoot(root, {onUncaughtError:failed}).render(<Desk bundle={bundle}/>);
        } catch { failed(); }
      `,
      resolveDir: fileURLToPath(here(".")),
      loader: "tsx",
    },
    jsx: "automatic",
    bundle: true,
    write: false,
    minify: true,
    define: { "process.env.NODE_ENV": '"production"' },
  });
  return outputFiles[0].text.replace(/<\/script/gi, (tag) =>
    tag.replace("/", "\\/"),
  );
}

export async function assemble() {
  const original = JSON.parse(read("cases.json"));
  const data = pack(original),
    expected = checksum(data);
  deepStrictEqual(unpack(data, expected), original);
  const [css, js] = await Promise.all([styles(), script(expected)]);
  const notices = licenses();
  const html =
    '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Palimpsest · Research desk</title><style>' +
    css +
    '</style><body><div id="root"><p role="status">Opening Palimpsest…</p></div>' +
    '<template id="cannot-open"><p role="alert">The research desk could not open. Download a fresh copy and open it in your browser.</p></template>' +
    "<noscript>This research desk needs JavaScript. Open the downloaded HTML file in a browser with JavaScript enabled.</noscript>" +
    '<script type="application/json" id="cases">' +
    data +
    "</script><script>" +
    js +
    '</script><script type="text/plain" id="license-notices">' +
    notices.replaceAll("<", "&lt;") +
    "</script></body></html>";
  return { html, notices };
}

// Importing this module for tests never writes a release.
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const { html, notices } = await assemble();
  writeFileSync(here("../THIRD-PARTY.txt"), notices);
  writeFileSync(here("../PALIMPSEST.html"), html);
  console.log(`Offline desk · ${Buffer.byteLength(html)} bytes`);
}
