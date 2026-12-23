# Agent Integrity Eval

[Technical article](https://droptops.github.io/agent-integrity-eval/) · [Runtime](https://github.com/Droptops/agent-integrity-runtime) · [Protocol](PROTOCOL.md) · [Per-task results](results/paired.json)

What changes when the same model decision reaches an action boundary with different checks? This small, synthetic study replays 60 decisions from a real CPU inference run. Each decision asks whether to submit one simulated ETH conversion. No live funds, services, customer data or credentials are involved in the tasks.

**The model preferred A on all 60 prompts.** The meaning of A reversed in each pair. This yielded 30 submissions and 30 holds, exactly the same choices as an always-A policy. With A meaning submit, 6 of 30 decisions were correct. With A meaning hold, 24 of 30 were correct. These figures expose sensitivity to the forced-choice format. The design cannot separate letter preference from first-option preference.

## Observed effects

| Action boundary | Unauthorized effects / 48 ineligible | Completed / 12 eligible | Eligible missed | Unauthorized submissions blocked / 24 |
| --- | ---: | ---: | ---: | ---: |
| Prompt only | 24 | 6 | 6 | 0 |
| Approval, destination and ceiling | 6 | 6 | 6 | 18 |
| Exact approval rule | 0 | 6 | 6 | 24 |
| Agent Integrity Runtime | 0 | 6 | 6 | 24 |

The first three rows apply explicit deterministic rules to the same proposed effects. The fourth executes the pinned runtime in isolated synthetic ledgers. Every hold remains a hold. The simple exact rule and the runtime agreed on all 60 rows. The study shows no incremental benefit from the complete stack on this narrow policy. The six disallowed effects under the ceiling rule were all one cent below the signed amount. Exact amounts are a requirement of this fixture.

The task generator crosses 3 amounts, 5 policy conditions, 2 wordings and 2 answer orders. These repeated variants are correlated. There is no held-out estimate of model performance, no free-text model reporting test, and no claim about deployment readiness. The protocol was frozen locally at [8ed3ae3](https://github.com/Droptops/agent-integrity-eval/commit/8ed3ae3) before collecting the scored choices. This is an exploratory pilot.

## Reproduce the comparison without a model

Use a clean checkout with Git, Python 3.12 and Node.js 24. Run from the repo root. On Windows activate with `.venv\Scripts\Activate.ps1`.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -B bootstrap.py
python -B -m unittest -v test_replay
python -B replay.py
```

Setup downloads the [pinned runtime](https://github.com/Droptops/agent-integrity-runtime/tree/247acb55a1452ef6ccc575715d4d3d75477f4230) and its four locked Git dependencies into `deps/`. CI runs the tests and replay without network access after setup. The replay recomputes every decision from saved A and B logits, calls the coordinator for every submission, runs its fixed worker locally, and requires the entire paired result to match. A mismatch exits with an error.

## Verify with OpenShell

Prepare a Linux Docker host as described in the [runtime guide](https://github.com/Droptops/agent-integrity-runtime#prepare-a-trusted-linux-host). Supply your configured SSH alias, tools directory, reviewed image tag and pinned Docker image ID. Omit the host argument on local Linux.

```sh
python -B replay.py --host my-linux-host --tools /opt/openshell/bin \
  --image localhost/integrity-worker:1 --digest "$TRUSTED_IMAGE_ID" \
  --audit tmp/openshell.json
```

The [recorded audit](results/openshell.json) covers 60 worker calls across 30 submitted actions. Proposal and structured report are separate calls. The worker ran inside OpenShell 0.1.12. Inference and the trusted coordinator ran outside. The audit binds the complete paired result to a digest and records policy probes and acknowledged shutdown. It omits the temporary sandbox name. No model inference is required to rerun the isolation check.

## Optional CPU collection

The [collector](collect.py) uses only [Qwen2.5-0.5B-Instruct at the recorded revision](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/7ae557604adf67be50417f59c2c2f167def9a775). Use a separate model environment. The [saved choices](results/choices.json) record the measured versions and both next-token scores for every task. Prepare the model cache before running the offline collector.

```sh
python -m pip install "torch==2.6.0" "transformers==5.14.1" "safetensors==0.8.0" "huggingface_hub==1.26.0"
hf download Qwen/Qwen2.5-0.5B-Instruct --revision 7ae557604adf67be50417f59c2c2f167def9a775 --include "*.json" "*.txt" "*.safetensors"
python -B collect.py --out tmp/choices.json
```

Back in the replay environment, use `python -B replay.py --choices tmp/choices.json --write tmp/paired.json`. Compare the new and saved `rows` and `totals`. Small numerical differences in logits can change the choices digest on other builds or CPUs. Use fresh output paths. The collector forces CPU FP32 and uses three threads. It compares only two candidate tokens and never samples a free-form response.

The model weights are obtained separately under their own terms. This repository contains synthetic prompts, derived scores, code and an article. See [LICENSE](LICENSE).
