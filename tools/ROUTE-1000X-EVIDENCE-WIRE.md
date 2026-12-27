# Acknowledged evidence wire ledger — separate, default-off experiment

Pinned reference: exact Android/Termux 10.6 commit
`d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`. The two existing source
files are pinned by SHA-256 in the runner. This experiment is independent
of the adaptive route, warm bootstrap and Java runner patches. Nothing is
applied to production source, Android installation or another branch.
Even in a disposable patched tree, the normal `AndroidTurn` constructor
has `evidence_delta=False`.

## Hypothesis

The existing serializer already prunes repeated evidence history after
ten records and abbreviates large exact repeated goals within the same
model turn. Further text-only reduction must not confuse "wrote to a
local pipe" with "model received the preceding observation", or treat
a fact ID as proof that its contents stayed unchanged. Also, the original
pending-call path applies the long-goal abbreviation even after an
observed context compaction or recovery: it is safer to resend the
complete original goal in that case.

The candidate uses a bounded **acknowledged, exact-value ledger of
text-only evidence rows** in one live model turn. It does not change model
instructions, action indices, tools, permitted operations, original
proof table, goal interpretation, result validation, Android actuation
or STOP rules.

- Only the existing authenticated dynamic call, after its scoped
  arguments and cancellation check pass, acknowledges the packet. Neither
  a partial response, write success, stale reply, incorrect call ID or
  invalid selection authorizes later elision. The ordinary full
  `Objectives` verifier still independently accepts or rejects each
  proposed result and proof; an acknowledgment is not user permission.
- Exact comparisons use private scalar snapshots with a copy of the
  visible label list, reusing a snapshot only after value and scalar-type
  equality. No hash collisions, mutable row alias, saved screenshots or
  cross-turn cache. A same-ID changed fact and every unseen local screen
  are resent. Valid IDs enumerate the current full proof table, not a
  previous or fabricated table. Removed/expired IDs are dropped from
  the ledger during the next acknowledgment.
- Always send selected proof rows, latest per-app rows, current and
  previous physical screen (if present), previous model-visible screen
  and all local screens after it. Preserve all options/indices, actual
  receipts, goal/constraints/user responses, and the original executed
  action history tail policy. No changes are made to input screen data
  or to the actual proof ledger; use the existing geldige_beurten contract
  when omitting acknowledged older rows.
- Full context and original user goal are resent after observed context
  compaction, rejected calls or recovery, task/turn binding changes,
  route interruption, a gap beyond eight ticks, or unidentified prior
  acknowledgment. Repeat a full evidence table after at most 23
  consecutive compacted packets even on a stable run. Hard requirements,
  missing conditions, user choices and detail checks keep at least as
  much evidence as the original serializer, and their current text is
  unchanged. Do not add compression to ordinary visual or non-evidence
  tasks. Unknown evidence structure is handled in full.
- Finish, STOP, reconnect and protocol/cancellation errors explicitly
  erase the ledger. Its current binding includes the actual thread and
  turn and the original goal/app scope. Memory stays bounded to the
  existing 32 evidence rows. The model still owns interpretation of
  individual visible facts; the local verifier checks the original
  full private table rather than the compact wire representation.

An authenticated call is evidence of delivery under the existing tool
protocol, **not proof** that a real model remembers or correctly reasons
about every earlier record. Only context compaction events actually observed
by the adapter cause its explicit resync. A silently lost model context or
unobserved event is not independently detectable; real-model regression
measurement remains required.

## Reproduce

```sh
python3 tools/route20x/termux/compare_evidence_wire.py /path/to/ai-knop-checkout --repeats 7 > paired.json
```

The runner validates the pinned manifest and exact Android runtime/Brain
hashes, patches only a temporary candidate tree, runs original traffic
and runtime fixtures on each arm and 16 candidate tests, then alternates
seven paired host replays. The replays use real 10.6 `Objectives.prepare`
and `AndroidTurn` with a scripted authenticated tool host. An independent
receiver reconstructs exact current valid facts from wire text and its
earlier delivered records. It deliberately clears its cache at synthetic
context-compaction/rejection events. No device, actual Codex process,
real model, user data or network request is invoked.

The seven scenarios include short/long text, local gaps, visual controls,
same-ID adversarial historical changes, recovery of a long exact goal and
hard constraints. They are artificial inputs, not a representative phone
trace. The test verifies current indices, metadata, pinned proof rows,
current/latest app records, previous and new local observations and the
original executed history tail. The dedicated full Brain fixture runs
the actual normal result verifier with a correct proof, an invalid proof
and STOP, including explicit erasure of the retained adapter. The
additional seeded test runs 40 mixed 50-tick text timelines with skips,
stale receipts, context changes, invalid selections, and mutated facts.
The host supplies fixture actions, not independent model-generated
decisions.

## Observed deterministic wire sizes

| Scenario | Packets | 10.6 text bytes | Candidate text bytes | Reduction |
|---|---:|---:|---:|---:|
| Short text | 12 | 15,645 | 12,922 | 17.40% |
| Long text | 100 | 525,623 | 475,806 | 9.48% |
| Local gaps | 72 | 391,895 | 354,994 | 9.42% |
| Visual control | 70 | 373,823 | 373,823 | 0% |
| Changed history | 35 | 166,851 | 147,229 | 11.76% |
| Long goal recovery | 30 | 152,440 | 141,591 | 7.12% |
| Hard constraints | 35 | 168,524 | 156,570 | 7.09% |
| All | **354** | **1,794,801** | **1,662,935** | **7.35%** |

Candidate exact reconstruction 354/354; baseline 315/354 under this
specific independent receiver. The 39 designed counterexamples in the
baseline consist of 19 packets after the synthetic same-ID mutation of
an older record and 20 packets after the synthetic receiver loses the
long goal at a context compaction/rejection. In the first scenario the
old serializer assumes unchanged records; the second demonstrates that
it sends an abbreviated reference rather than the full goal after that
observed resync. This does **not** mean the real baseline model failed
39 real tasks, nor that older live Objective records necessarily mutate
that way in practice. The candidate explicitly fixes the transport
assumptions while the existing proof/action validation stays the same.

Text payload bytes exclude image bytes and outer JSON/RPC framing. They
are not model tokens, API cost or elapsed model time. Ordinary visual
payload size is unchanged. The local adapter's median aggregate means
over seven alternating runs were **165.60 → 192.25 µs/packet**;
median paired added time **34.00 µs/packet**. Extra equality and safety
bookkeeping has a real local cost; no CPU speedup is claimed. The
per-case aggregate observations for all seven arms/pairs are retained in
`tools/route20x/termux/results/evidence-wire-local.json`. Detailed packet
records are emitted by the runner.

Both original traffic and runtime checks passed on both arms; all 16
candidate tests passed, including the 40 seeded sequences and the full
Brain invalid-proof/STOP test. All 57 frozen portable candidate suites
also passed (host executable shim for shell fixtures).

**Decision:** retain default-off. This is a conservative reduction in
synthetic text payload and stronger evidence continuity, with a CPU
tradeoff. Actual token/inference timing or correctness gains, field
privacy and physical STOP have not been independently measured. It
certifies neither 20× nor 1,000× end-to-end.
