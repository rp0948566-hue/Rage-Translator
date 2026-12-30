# Native Linux signed installation (engineering checkpoint)
The signature authenticates a release statement containing the exact ZIP digest,
product identifier, platform, and monotonic release sequence. Trust must come
from an independently provisioned Ed25519 publisher public key and an
independently known minimum release sequence, not from the downloaded ZIP.
No production private key or certificate is included.

Example publisher-side statement creation (run in an offline signing environment):
```bash
python3 -c 'import hashlib,json,sys; p=sys.argv[1]; print(json.dumps({"schema":1,"product":"rage-translator","platform":"linux-x86_64","sequence":int(sys.argv[2]),"sha256":hashlib.file_digest(open(p,"rb"),"sha256").hexdigest()},sort_keys=True))' native.zip 34 > release.json
openssl pkeyutl -sign -inkey /secure/publisher-ed25519-private.pem -rawin -in release.json -out release.sig
```
Never give the private key to users or include it in the ZIP.

Install using a **separately trusted** public key and minimum sequence:
```bash
python3 install-linux.py --root "$HOME/.local/share/rage-translator-signed" install-signed native.zip release.json release.sig /trusted/publisher-public.pem --minimum 34
```
Signed mode rejects digest-only installs, arbitrary activation, old sequences,
same-sequence different archives, key substitution, malformed statements and
invalid signatures. It snapshots the archive before extraction. Interrupted
activation can be retried with the exact signed release. Uninstallation
retains the monotonic floor. Key rotation is intentionally not automated.
Do not use this to claim production signing has been completed; the included
tests use temporary test credentials only.

Threat model: local OS-account compromise, malicious publisher key,
malicious installer code, rollback of the entire install directory by a
privileged adversary and arbitrary modification outside this managed
installer are outside the guarantee. A real production rollout needs an
independent audit, secure publisher key management, platform-specific
signatures and recovery/rotation policy.
