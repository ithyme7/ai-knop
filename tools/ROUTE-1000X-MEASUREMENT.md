# Independent paired Android measurement protocol v1

The old `route20x.score` is now **numeric diagnostics only**. Previously, well-shaped data marked `kind: android` and `verified: true` could produce `target_met: true` without authenticating a device or an independent reviewer. It still reports numerical eligibility and `declared_numeric_target_met`, but will never set acceptance or milestone flags. Do not equate this output to a measured speedup.

`route20x.attested_score` is a separate, fail-closed acceptance gate for a pre-registered plan and a physically independent observer. It does not generate data, connect to Android, inspect the user's private apps, install an APK, or start a model. There is no physical Android dataset in this repository. Signed host fixtures deliberately declare `kind: fixture` and all physical-attestation checks false; they can prove neither 20× nor 1000×.

## Time the complete user task, not only the runner

Use an independent, calibrated monotonic capture clock (e.g. high-speed video of approved synthetic test apps with a hardware-linked submission marker, or a separately instrumented test harness plus calibrated visual capture). Establish external clock resolution **and observation uncertainty**. Ordinary 60 Hz video can be insufficient for a 25 ms target.

For each trial record two closed, conservative intervals in integer nanoseconds:

- `submission_ns: [earliest, latest]`: actual final submit/Start input, **before** app resolution, routing, connection and runner initialization for that task. Use the same user interaction boundary in both arms. If the task requires a later confirmation or clarification, that time stays in the timed interval. Exclude only the user's initial typing before submission; do not start a fast stopwatch after selection or model request.
- `verified_result_ns: [earliest, latest]`: when the user-visible result or explicit accepted safe block is displayed **and** independent task-specific evidence shows the goal is satisfied (or correctly blocked). The independent observer may review the captured evidence afterward, but a model's own claim or runner `finish()` timing is not evidence. STOP trial ends at the visible stopped state; its independent evidence must also establish that no further action was attempted/accepted during the agreed post-STOP observation window.

Each bracket must be at least one declared clock-resolution unit wide. Reject overlapping start/result brackets. The eligible combined speedup uses the sum of **baseline lower bounds** divided by the sum of **candidate upper bounds**; exact integer comparison against the target, no rounded ratios. Compare conservative p95 in every group/category stratum. Also report the four signed first-arm strata (cold/warm × baseline/candidate first), using the same conservative lower/upper bounds. Each must avoid aggregate and p95 regression; a very large win in one order may not cover a slower opposite order. The overall 20×/1000× arithmetic remains unchanged; this additional gate prevents the specific order-sensitive failure witnessed in the idempotent-status emulator replication, not all potential sources of timing bias. The 14 signed-fixture verifier tests include an aggregate 1000× arithmetic counterexample that regresses when the candidate is submitted first. Report separate actual API call counts, not wrapper decisions, and the separately recorded warm-up costs. Internal runner milliseconds are optional diagnostics and never replace the external clock. When present, report the lower/upper amount not accounted for by the runner clock, allowing a 1 ms quantization margin.

Example only: a 25 s exact baseline and a candidate estimated at 25 ms with ±4 ms external duration uncertainty cannot establish 1000× just from their point estimates; use the conservative denominator. Hardware capture speed and source-level delays matter.

## Pre-register two arms and a representative task mix

Before collection, the independent plan owner pins:

- exact 10.6 source commit `d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3`, reviewed candidate commit (40 lowercase hex), APK SHA-256 per arm, Termux/config artifact digest per arm, same physical device pseudonym, same OS build/model configuration, permission and connection policy. The observer separately checks the installed APK/version against the pinned source/build; a digest alone does not establish a correct build.
- synthetic/nonprivate task corpus, start-state and independent oracle digests, and separate warm training corpus (never evaluation trials). Cold means no route-learning state and the predefined cold app/transport conditions. Warm means the identical approved training corpus and predefined ready state for both arms. Do not change the user's installed APK from this branch; an owner-controlled device maintainer needs separate authorization to prepare test arms.
- at least 100 cold and 100 warm paired trials, each with a unique opaque `case-0000` to `case-9999` id, at least 5 in **each** group/category stratum: `named_navigation`, `dynamic_navigation`, `read_content`, `multi_app`, `safe_block`, `stop_recovery`. Expected outcome is success for the first four, blocked for the last two. All attempts count, including wrong taps, wrong scope, post-STOP activity and false completion. Fix the mix before seeing results; report each stratum.
- a random 63-bit nonnegative integer seed and canonical paired order; the builder shuffles pairs and counterbalances first arm in each cold/warm group. Both arms of every pair are adjacent in the registered order, in one external monotonic clock domain. No substitutions, reordering, omitted runs or retraining after observing evaluation outcomes.

### Plan and observation fields

All JSON keys are exact, no unknown fields, duplicates or raw user content. Digests are lowercase SHA-256 hex (64 characters) unless otherwise noted; `device` is an opaque study-specific pseudonym, **not** IMEI/account/device serial or a hash of a low-entropy identifier. Use random pseudonyms. Fixture state/oracles must describe approved synthetic content only.

| Plan field | Meaning |
|---|---|
| `schema`, `kind`, `registered_ms` | 1, android (or fixture for host tests only), preregistration UTC epoch ms |
| `device`, `android_build`, `model_config`, `fixture_corpus`, `warm_training` | digests |
| `order_seed` | nonnegative integer ≤ 2^63−1 |
| `baseline_commit`, `candidate_commit` | exact full commit SHA |
| `baseline_apk`, `candidate_apk`, `baseline_termux`, `candidate_termux` | per-arm artifact digests |
| `tasks` | array of {id, group, category, expected, start_state, oracle}; state and oracle are digests |
| `order` | computed array of [id, arm]; arm is baseline/candidate |

Prepare a draft with all these fields except order; the builder will generate the signed order. Do not manufacture task outcomes or reviewed measurements.

| Review field | Meaning |
|---|---|
| `schema`, `kind`, `plan_sha256` | 1, same kind, hash of canonical signed plan |
| `device`, `android_build`, `model_config` | must match actual observed build/study |
| `capture_started_ms`, `capture_completed_ms` | independent signed UTC capture interval |
| `clock_resolution_ns` | positive calibrated external resolution |
| `checks` | all keys in attested_score.CHECKS, true for genuinely witnessed real review, false for fixture |
| `warmup_cost` | {baseline:{elapsed_ns,model_calls},candidate:{elapsed_ns,model_calls}}, measured separately |
| `runs` | array in exact order of the pre-registered plan |

Each run has id, arm, commit, apk, termux, start_state, oracle, training (warm_training digest or null for cold), submission_ns and verified_result_ns (brackets), outcome (success/blocked/failed), verified (true means independent evidence reviewed), model_calls (real upstream calls), runner_ms (optional internal integer or null), wrong_taps, wrong_scope, after_stop, false_completion (nonnegative counts), evidence_sha256. Actual independent proof including visual endpoint, accepted operation/STOP audit and upstream provider/session count evidence is kept out of the repo in an owner-controlled read-only evidence directory. Each trial has a unique evidence bundle file named `<sha256>.bin`; its locally checked hash binds its real observation to the signed trial. Include a trial-specific label even when no calls occurred. Do not copy secrets, prompts, arbitrary screenshots or user app content into a public repo. Size cap 256 MiB per artifact. The tool hashes files, never uploads, opens a device, or semantically interprets these artifacts. If capture is impossible or the verifier is uncertain, record a failed/unverified result; acceptance fails.

## External signing and scoring

Use **two distinct externally trusted Ed25519 public keys** (plan owner and independent observer); keep their private keys outside the candidate, repo, and executor. Pin each fingerprint via a trusted independent channel. The reviewer must inspect the evidence and independently reproduce the study, not generate a key from the candidate and sign its own claims. The tool cannot infer human independence or timestamp truth from signatures. Anchor the signed preregistration in a separate immutable/timestamped record before any timed attempt.

Example commands (offline; Python 3.12 and cryptography, OpenSSL for signing on external reviewer machines):

```sh
cd tools
python -m route20x.attestation_io preregister draft-plan.json > plan.json
python -m route20x.attestation_io canonical plan.json > plan.canonical
# On plan owner's trusted offline machine:
openssl pkeyutl -sign -rawin -inkey /private/plan-owner.pem -in plan.canonical -out plan.sig
# AFTER actual independent capture/reproduction, on observer's machine:
python -m route20x.attestation_io canonical review.json > review.canonical
openssl pkeyutl -sign -rawin -inkey /private/observer.pem -in review.canonical -out review.sig

# The review process supplies both separately pinned public-key fingerprints.
python -m route20x.attestation_io fingerprint plan-public.pem
python -m route20x.attestation_io fingerprint observer-public.pem
python -m route20x.attested_score plan.json review.json \
  --plan-signature plan.sig --observer-signature review.sig \
  --plan-key plan-public.pem --observer-key observer-public.pem \
  --plan-fingerprint "$TRUSTED_PLAN_FINGERPRINT" \
  --observer-fingerprint "$TRUSTED_OBSERVER_FINGERPRINT" \
  --evidence-dir /private/study-evidence --target 1000
```

Exit 0 only for a qualified signed Android study at the requested target; 1 for not met/fixture; 2 for invalid documents/evidence. The result remains conditional on externally genuine reviewers, physical timestamping and independent proof. A signature, a generated test fixture, a screenshot of a result, or a self-reported time is not sufficient. In this executor, only synthetic signed fixtures and the arithmetic/validation tests can run. No claim about actual S24 Ultra latency or readiness follows from these changes.
