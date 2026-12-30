# Rage Translator — Prompt Coach / research and evaluation
Version: trainer prototype 0.1, overlay for Rage Translator v0.2.1.
This is not a trained model checkpoint, and is not xQc's voice, persona or endorsement.
## Data flow
Research source manifest → access/rights check → human-reviewed behavioral annotation → original synthetic task prompts → group-disjoint train and holdout → generator (future) → independent evaluator → candidate metrics → human semantic review and deployment gate.
Use public video links to discover useful practices: rapid spoken iteration, feedback on observed behavior, explicit boundaries, visual references, technical vocabulary, dividing independent work, and checkpointed tests. Do not copy full captions into training; require verified rights and consent for other material. No automatic account login or cloud upload.
## Implementation
- src/coach.rs generates optional, local suggestions for missing triggers, expected behavior, references, scope, parallel work and verification; does not modify the user's text. Integrated into session draft response and UI; **Rust build not verified**.
- sources.json records what was actually accessed and what was not. The Instagram reel remains unavailable. Agent Reach is not installed; its docs were verified and the adapter defaults to dry-run. It is not an inference engine.
- build_dataset.py creates 28 training and 8 holdout examples, original synthetic, split by family. Small seed set, not representative of all real users.
- evaluate.py checks required and forbidden fragments, state, missing predictions and duplicate IDs. It does not score semantic equivalence or downstream success.
- qualify_local.py evaluates actual local deterministic draft API. baseline-report.json is the original v0.1 binary; no claim about the new Rust module.
- For an actual model trial, generate JSONL predictions on holdout with id,state,prompt,question. Run python3 trainer/evaluate.py predictions.jsonl. Do not train on holdout. Freeze and expand to independently labeled real, rights-cleared multilingual examples by user consent.
## Next gate
Compare raw input, generic rewrite, structured coaching, and model-specific rendering on the same held-out tasks. Require zero known critical constraint/literal/reversal failures, track precision/recall and clarify rate, human blinded preference, downstream task success, p50/p95/p99 latency and resource usage. Use separate evaluator and human review; no self-rated 100%. Fine-tune only if evaluations show a measurable gain, starting from an appropriately licensed local model. Keep all research collection out of real-time request path; ship pinned reviewed rules only. 
## Usage
Overlay this archive into a fresh extraction of the saved v0.2.1 development package. Verify both archives, then execute:
    python3 trainer/build_dataset.py
    python3 trainer/evaluate.py --self-test
    python3 trainer/research_adapter.py xqc-first
    bash build.sh
Run the optional research adapter with --run only after reviewing and installing the official Agent Reach tool; it does not install it. Do not run unknown repository installation scripts as part of the laptop application.
