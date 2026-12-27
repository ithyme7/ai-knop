# Read + navigation source feasibility audit

Independent native fixture passes exist for command+WAIT (run 52094644836) and prefix loading (run 52127542018). Before combining them, reproduce the exact compilation-input manifests from their frozen Git objects. This is a source-only audit, **not an integrated build**.

From a complete local repo clone (Python 3.12+, Git):
```sh
python tools/route20x/combined-read-nav-audit/materialize_inputs.py . /tmp/route-audit-inputs
python tools/route20x/combined-read-nav-audit/audit_sources.py /tmp/route-audit-inputs/ai-knop /tmp/route-audit-inputs/inputs /tmp/route-audit-work
diff tools/route20x/combined-read-nav-audit/audit.json /tmp/route-audit-work/audit.json
```

All three manifest hashes matched offline in the local workspace; the independently written static audit reproduced the same conflict inventory on a second materialization. The checkout materializer itself has not yet been executed against a complete native Git clone in this workspace. The merge directory contains deliberately unresolved conflicts and must never be compiled, installed or used as an APK source. 30 changed/added files, eight overlapping files, 33 conflicting hunks. The maps establish exact source identity, not APK identity or timing.

Next integration must preserve the newer Atlas-only API35 signed-fixture identity, never enable the old RouteKernelBridge route executor in parallel, and dispatch local exact-only reading and literal navigation mutually exclusively. Preserve immutable submission, copied-source/privacy checks, no action and no model for local-only reads, fresh independent proof, approval epoch, STOP, and private notice. In particular reconcile Live.Run.reserve closed-permit with localExactOnly refusal, LiveScreen's independent read/navigation scans and LiveAgent's start/cleanup paths. No automatic conflict resolution or weakening of either evidence gate. New integrated binary must pass both native matrices and cross-entry negative controls before comparison with the pinned baseline.

No physical tests, no model calls, no production or phone changes.
