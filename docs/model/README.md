# Local investigation assistant

## What was tested

Two real CPU inferences were recorded on 17 December 2026 against the public source extracts in [data/sources.json](../../data/sources.json). No model weights or executables are included. The evidence IDs have the meanings in the [evidence register](../approved/evidence.md).

| Evidence | Model decision | Follow-up |
| --- | --- | --- |
| [M1 and M2](M1-run.json) | Exclusion of peer-to-peer transfers, cross-check | Verify the size of the exclusion independently across earlier periods. |
| [K1, K2, K3 and K4](K1-run.json) | Mix of fee-bearing transactions, cross-check | Compare merchants and payment categories on the same historical basis. |

Each JSON record contains the actual model decision in `selection`, model and prompt versions, input and evidence fingerprints, exact excerpt offsets and the resulting draft. Neither case establishes how well the model would perform on an unseen issuer.

## How decisions are bounded

The assistant receives a frozen set of at most twelve public passages, one retrieval pass and at most one repair. A small vocabulary locates literal phrases in the excerpts. The server assembles candidate explanations for the concepts found. The model selects a candidate and a way to test it, or abstains. The server renders that pair using controlled language. It does not accept free-form numerical claims or citations from the model.

The model sees only matched text fragments and authored hypotheses. It has no browser, filesystem, account, trading or write tools. It cannot change any value or analyst decision. The word **validated** refers to the evidence IDs, source spans and allowed shape of the selection. Whether the proposed test is economically useful requires judgment.

Offsets use Unicode character positions, start inclusive and end exclusive, in the exact supplied excerpt. The optional fact references are empty when the input is a source excerpt rather than an individual normalized observation. The evidence digest binds source IDs and text. The input digest covers the structured candidate list. The prompt digest covers the fixed instruction. For short evidence anchors, quote match alone cannot validate a causal claim.

- **Offline** makes no call and returns an unavailable status.
- **Recorded** reuses only a matching private capture, checks the evidence digest and prompt, and reconstructs the displayed passages and wording. Changed or unsupported inputs cannot silently reuse the capture.
- **Local** calls the configured loopback-only llama.cpp server. A failed connection returns an unavailable status. An invalid output is rejected after one retry.
- **Historical replay** excludes this component entirely, including modern recorded results.

## Reproduce the optional live run

The tested model was [Qwen2.5 0.5B Instruct, GGUF Q4_K_M](https://huggingface.co/bartowski/Qwen2.5-0.5B-Instruct-GGUF/blob/main/Qwen2.5-0.5B-Instruct-Q4_K_M.gguf), file size 397,808,192 bytes, SHA-256 `6eb923e7d26e9cea28811e1a8e852009b21242fb157b26149d3b188f3a8c8653`. Check the downloaded weights before opening them. The tested [llama.cpp release](https://github.com/ggml-org/llama.cpp/releases/tag/b13418) was b13418, commit b06819177. The Linux CPU release archive used here had SHA-256 `acc02513631850b59f377104d043a054681a10d73a111e5933c52745c90a0f39`. On a Mac choose the matching arm64 build. Results can differ between platforms.

In one terminal, run a private local server with the following arguments after obtaining the weights and the matching binary. Keep model tools disabled. Stop the process when finished.

```sh
llama-server -m Qwen2.5-0.5B-Instruct-Q4_K_M.gguf --offline \
  --host 127.0.0.1 --port 18086 --no-ui -t 3 -c 4096 -np 1 \
  -a qwen2.5-0.5b-instruct-q4_k_m
```

In another terminal, from the project directory in the Python environment, run the following commands. Set the same port for any local API process that needs the model. The model server must share its network namespace. A host server cannot be reached from an isolated container through container loopback.

```sh
export PALIMPSEST_MODEL_PORT=18086
RUN_LOCAL_EVIDENCE_CHECK=1 python3 -m unittest -v tests.test_investigate
python3 - <<'PY'
import json
from pathlib import Path
from engine.investigate import investigate

sources = json.loads(Path("data/sources.json").read_text())
for ids in ({"M1", "M2"}, {"K1", "K2", "K3", "K4"}):
    passages = [
        {key: source[key] for key in ("id", "text", "available")}
        for source in sources if source["id"] in ids
    ]
    print(json.dumps(investigate(passages, mode="local"), indent=2))
PY
```

Settings are temperature zero, seed one, at most 80 output tokens and a constrained JSON object. No hosted service or API key is needed. Use only a trusted local runtime. Do not pass private research notes or nonpublic material.
