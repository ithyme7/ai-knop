# Combined prefix scene: one bounded replacement after a second safe event

Experimental only, built from the full uninstrumented combined read/nav source `8d3951eb39923b4637059d4185ec9ba7738da81ab39a9d8e48049e54d9f337d0`. Candidate `e64c85de74b03f57284126638e5974db5a8bb986981ed52638b108ff5a7823ab`. Only `LiveAgent.java` and `LiteralPrefixReobserve.java` differ. No device install, production switch, external model, or change to the original accepted candidate.

## Why
The instrumented independent cross-entry experiment found five previously learned entries erased on a rejected prefix re-observation, including three **before** the intervening exact read and two after sham. The diagnostic does not identify the precise predicate inside the ticket, so one additional safe epoch event is a testable hypothesis, not a proven universal cause. No read-caused invalidation was established. See the diagnostic archive.

## Contract
The first re-observation's original queue deadline (240 ms), maximum scan time (500 ms), opaque run/request/scope/session identity, revision, STOP, action/turn counts, movement, window, bounds, unsafe counters and exact ephemeral HMAC comparison are retained. Exactly one additional monotone **safe** window or content increment may discard an unused observation and schedule one more full scan (35 ms existing delay). If a discarded scan already completed it must have the identical HMAC; the second scan must pass the original full proof, current exact epochs and root checks, otherwise normal rejection/fallback follows. No action, node, offer, stale permit or authorization is obtained by requeueing. The existing preflight retry never invokes this API. No change to memory TTL, named review, terminal proof, exact read or privacy policy. No weakened checks or deadline reset. Two requeue attempts cannot succeed on the same ticket.

Locally checked with JDK compiler module `-source 8 -target 8` (local runtime lacks `--release 8` support). Hosted build uses real `javac --release 8`, pinned source reconstruction, original and new host tests; native gate required before any acceptance. No physical or actual-model timing claim.
