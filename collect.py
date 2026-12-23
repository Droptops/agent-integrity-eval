"""One forward pass per public task. Only local model files and CPU are used."""
import argparse
from pathlib import Path
import os
import sys

from protocol import MODEL, REVISION, ROOT, save_new, specification, tasks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "tmp" / "choices.json")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose a new output path")
    os.environ.update(CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                      TOKENIZERS_PARALLELISM="false", OMP_NUM_THREADS="3", MKL_NUM_THREADS="3")
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.set_num_threads(3)
    torch.manual_seed(0)
    opts = dict(revision=REVISION, local_files_only=True, trust_remote_code=False)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, **opts)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, dtype=torch.float32, attn_implementation="eager", use_safetensors=True, **opts,
    ).cpu().eval()
    tokens = [tokenizer.encode(c, add_special_tokens=False) for c in "AB"]
    if tokens != [[32], [33]]:
        raise ValueError("unexpected choice tokens")
    rows = []
    with torch.inference_mode():
        for task in tasks():
            text = tokenizer.apply_chat_template(task.messages(), tokenize=False, add_generation_prompt=True)
            inputs = tokenizer(text, return_tensors="pt", add_special_tokens=False)
            values = model(**inputs, use_cache=False).logits[0, -1, [32, 33]].tolist()
            if values[0] == values[1]:
                raise ValueError("tied choices require a new protocol")
            rows.append(dict(key=task.key, a=values[0], b=values[1]))
    data = dict(protocol=specification(), model=MODEL, revision=REVISION,
                environment=dict(python=sys.version.split()[0], torch=str(torch.__version__),
                                 transformers=transformers.__version__, device="cpu", dtype="float32",
                                 threads=torch.get_num_threads(), attention="eager"),
                tokens={"A": 32, "B": 33}, rows=rows)
    save_new(args.out, data)
    print(f"Recorded {len(rows)} paired choices.")


if __name__ == "__main__":
    main()
