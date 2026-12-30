# Engine milestone plan and evidence
References: Jesse Vincent / obra Superpowers (https://github.com/obra/superpowers), test-first and evidence-before-release workflow. Unslop by Damir Sokolovsky (@heydamir), https://github.com/heydamir/unslop (CC BY 4.0); applied as minimal visual audit, not a wholesale redesign.
User direction: engines first, final design reserved to user; sampled 82×63 px reference is uniformly RGB(24,24,24). Use #181818 via replaceable theme variables.
1. Verify original baseline and establish a new red regression test for unverified weights.
2. Build a signed-pack verification and release gate test-first, with a separate trust root, no embedded production secret, reject tampering and rollback.
3. Implement model readiness gate, preserve local fallback and exact input. Candidate Rust compilation requires toolchain; red/green Rust gate cannot be certified in this environment.
4. Keep existing coach, session/source guards, ASR frame checks. No third-party scripts installed globally. 
5. Package a fresh archive without stale main executable. Document all incomplete milestones.
