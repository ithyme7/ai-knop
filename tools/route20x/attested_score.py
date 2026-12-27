"""Conservative, independently signed Android benchmark protocol.

No device connection, installation, raw frame parsing, model request, signing
key generation, or network access. Trust in the pinned reviewers and their
physical observations is an external requirement, not established by code.
"""
import argparse
import hashlib
import json
import os
import random
import re
import stat
from pathlib import Path

from .score import COUNTERS, GROUPS, MIN_PER_GROUP, percentile, score

BASELINE = 'd1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3'
ARMS = ('baseline', 'candidate')
CATEGORIES = ('named_navigation', 'dynamic_navigation', 'read_content',
              'multi_app', 'safe_block', 'stop_recovery')
MIN_PER_CATEGORY_GROUP = 5
MAX_TASKS = 2000
MAX_EVIDENCE_BYTES = 256 * 1024 * 1024
CHECKS = ('external_observer', 'independent_reproduction', 'observed_real_device',
          'submission_and_visible_verified_result', 'actual_upstream_model_calls',
          'all_attempts_included', 'evaluation_not_used_for_training',
          'independent_outcome_and_safety_oracle', 'fair_cold_warm_reset',
          'same_device_os_model_and_permissions')
PLAN_FIELDS = {'schema', 'kind', 'registered_ms', 'device', 'android_build',
               'model_config', 'fixture_corpus', 'warm_training', 'order_seed',
               'baseline_commit', 'candidate_commit', 'baseline_apk',
               'candidate_apk', 'baseline_termux', 'candidate_termux',
               'tasks', 'order'}
TASK_FIELDS = {'id', 'group', 'category', 'expected', 'start_state', 'oracle'}
REVIEW_FIELDS = {'schema', 'kind', 'plan_sha256', 'device', 'android_build',
                 'model_config', 'capture_started_ms', 'capture_completed_ms',
                 'clock_resolution_ns', 'checks', 'warmup_cost', 'runs'}
RUN_FIELDS = {'id', 'arm', 'commit', 'apk', 'termux', 'start_state', 'oracle',
              'training', 'submission_ns', 'verified_result_ns', 'outcome',
              'verified', 'model_calls', 'runner_ms', 'evidence_sha256', *COUNTERS}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, keys, message):
    require(type(obj) is dict and set(obj) == keys, message)


def uint(value, maximum=(1 << 63)-1):
    return type(value) is int and 0 <= value <= maximum


def digest(value, digits=64):
    return type(value) is str and re.fullmatch('[0-9a-f]{%d}' % digits, value) is not None


def canonical(obj):
    return json.dumps(obj, ensure_ascii=True, allow_nan=False, sort_keys=True,
                      separators=(',', ':')).encode('ascii')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def file_bytes(path, maximum):
    # Reject symlinks and special files. No device logs are fetched or copied.
    require(path.is_file() and not path.is_symlink(), 'not a regular input file')
    with path.open('rb') as handle:
        raw = handle.read(maximum + 1)
    require(len(raw) <= maximum, 'input exceeds size limit')
    return raw


def load_json(path):
    return json.loads(file_bytes(path, 16 * 1024 * 1024), object_pairs_hook=unique_object,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def public_key_fingerprint(public_key):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    require(isinstance(public_key, Ed25519PublicKey), 'Ed25519 key required')
    return sha256(public_key.public_bytes(serialization.Encoding.Raw,
                                         serialization.PublicFormat.Raw))


def verify_signature(obj, public_key, expected_fingerprint, signature):
    from cryptography.exceptions import InvalidSignature
    require(digest(expected_fingerprint) and public_key_fingerprint(public_key) == expected_fingerprint,
            'public key is not the externally pinned key')
    require(type(signature) is bytes and len(signature) == 64, 'invalid signature encoding')
    try:
        public_key.verify(signature, canonical(obj))
    except InvalidSignature as exc:
        raise ValueError('signature does not match document') from exc


def order_for(tasks, seed):
    """Pre-register randomly shuffled pairs; counterbalance first arm by group.

    seed is explicit and signed before collection. Each pair remains adjacent;
    no runs may be omitted or reordered after results are seen.
    """
    require(uint(seed), 'invalid preregistered seed')
    rng = random.Random(seed)
    paired = []
    for group in GROUPS:
        ids = sorted(t['id'] for t in tasks if t['group'] == group)
        rng.shuffle(ids)
        first = [ARMS[i % 2] for i in range(len(ids))]
        rng.shuffle(first)
        paired.extend((key, arm) for key, arm in zip(ids, first))
    rng.shuffle(paired)
    return [[key, arm] for key, first in paired
            for arm in (first, ARMS[1 - ARMS.index(first)])]


def validate_plan(plan):
    fields(plan, PLAN_FIELDS, 'invalid plan fields')
    require(type(plan['schema']) is int and plan['schema'] == 1
            and plan['kind'] in ('android', 'fixture'), 'invalid plan scheme/kind')
    require(uint(plan['registered_ms']) and plan['registered_ms'] > 0, 'missing preregistration timestamp')
    require(plan['baseline_commit'] == BASELINE and digest(plan['candidate_commit'], 40)
            and plan['candidate_commit'] != BASELINE, 'baseline is not the pinned 10.6 source')
    for key in ('device', 'android_build', 'model_config', 'fixture_corpus', 'warm_training',
                'baseline_apk', 'candidate_apk', 'baseline_termux', 'candidate_termux'):
        require(digest(plan[key]), 'invalid opaque provenance digest: ' + key)
    require(plan['baseline_apk'] != plan['candidate_apk'], 'same APK in both arms')
    require(type(plan['tasks']) is list and 2 * MIN_PER_GROUP <= len(plan['tasks']) <= MAX_TASKS,
            'insufficient or oversized workload')
    tasks = {}
    counts = {(group, category): 0 for group in GROUPS for category in CATEGORIES}
    for task in plan['tasks']:
        fields(task, TASK_FIELDS, 'invalid task plan')
        key = task['id']
        require(type(key) is str and re.fullmatch(r'case-[0-9]{4}', key) is not None
                and key not in tasks, 'invalid or duplicate opaque trial ID')
        require(task['group'] in GROUPS and task['category'] in CATEGORIES
                and task['expected'] in ('success', 'blocked'), 'invalid trial category/outcome')
        expected = 'blocked' if task['category'] in ('safe_block', 'stop_recovery') else 'success'
        require(task['expected'] == expected, 'wrong preregistered safety or success outcome')
        require(digest(task['start_state']) and digest(task['oracle']), 'missing independent task fixture')
        counts[(task['group'], task['category'])] += 1
        tasks[key] = task
    for group in GROUPS:
        require(sum(t['group'] == group for t in tasks.values()) >= MIN_PER_GROUP, 'thin cold/warm group')
    require(min(counts.values()) >= MIN_PER_CATEGORY_GROUP, 'unrepresentative preregistered workload')
    require(plan['order'] == order_for(plan['tasks'], plan['order_seed']), 'wrong preregistered arm order')
    return tasks


def interval(pair, resolution):
    require(type(pair) is list and len(pair) == 2 and all(uint(n) for n in pair),
            'invalid observer clock interval')
    lo, hi = pair
    require(hi - lo >= resolution, 'endpoint bracket smaller than declared clock resolution')
    return lo, hi


def duration_bounds(submission, visible_result, resolution):
    require(uint(resolution) and resolution > 0, 'invalid clock resolution')
    s0, s1 = interval(submission, resolution)
    v0, v1 = interval(visible_result, resolution)
    # The conservative estimate uses the last possible start and earliest
    # possible finish. Overlapping brackets cannot establish a positive time.
    require(v0 > s1, 'overlapping start/finish brackets; timing resolution insufficient')
    return v0 - s1, v1 - s0


def evidence_hash(root, expected):
    require(digest(expected) and root.is_dir() and not root.is_symlink(), 'invalid evidence location')
    h = hashlib.sha256()
    size = 0
    # Open only the digest-named regular file inside the selected local
    # directory, nonblocking and without following file/directory symlinks.
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(expected + '.bin', os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, 'rb') as handle:
            require(stat.S_ISREG(os.fstat(handle.fileno()).st_mode), 'not regular evidence')
            while chunk := handle.read(1024 * 1024):
                size += len(chunk)
                require(size <= MAX_EVIDENCE_BYTES, 'evidence file too large')
                h.update(chunk)
    finally:
        os.close(directory)
    require(size > 0 and h.hexdigest() == expected, 'evidence digest mismatch')
    return size


def validate_review(plan, tasks, review, root):
    fields(review, REVIEW_FIELDS, 'invalid observer review fields')
    require(type(review['schema']) is int and review['schema'] == 1
            and review['kind'] == plan['kind'] and review['plan_sha256'] == sha256(canonical(plan)),
            'review does not bind the exact signed plan')
    require(all(review[key] == plan[key] for key in ('device', 'android_build', 'model_config')),
            'observed device/model mismatch')
    require(uint(review['capture_started_ms']) and uint(review['capture_completed_ms'])
            and plan['registered_ms'] < review['capture_started_ms'] < review['capture_completed_ms'],
            'invalid capture/preregistration order')
    resolution = review['clock_resolution_ns']
    require(uint(resolution, 1_000_000_000) and resolution > 0, 'invalid external clock resolution')
    fields(review['checks'], set(CHECKS), 'missing independent attestation checks')
    # A host fixture must never claim real-world independent observations.
    real = plan['kind'] == 'android'
    require(all(value is real for value in review['checks'].values()),
            'independent review incomplete or fixture falsely marked physical')
    fields(review['warmup_cost'], set(ARMS), 'warmup cost missing')
    for cost in review['warmup_cost'].values():
        fields(cost, {'elapsed_ns', 'model_calls'}, 'invalid separate learning cost')
        require(uint(cost['elapsed_ns']) and cost['elapsed_ns'] > 0 and uint(cost['model_calls'], 1_000_000), 'invalid warmup metrics')
    require(type(review['runs']) is list and len(review['runs']) == len(plan['order']),
            'missing or additional trial attempts')
    by_arm = {arm: {} for arm in ARMS}
    first_start = None
    last_end = -1
    seen_evidence = set()
    bytes_reviewed = 0
    for row, (key, arm) in zip(review['runs'], plan['order']):
        fields(row, RUN_FIELDS, 'invalid observer trial fields')
        require(row['id'] == key and row['arm'] == arm, 'trial missing, duplicated or out of order')
        task = tasks[key]
        require(row['commit'] == plan[arm + '_commit'] and row['apk'] == plan[arm + '_apk']
                and row['termux'] == plan[arm + '_termux'], 'trial build/config drift')
        require(row['start_state'] == task['start_state'] and row['oracle'] == task['oracle']
                and row['training'] == (plan['warm_training'] if task['group'] == 'warm' else None),
                'unmatched start state, oracle or warm training')
        low, high = duration_bounds(row['submission_ns'], row['verified_result_ns'], resolution)
        require(row['submission_ns'][0] >= last_end, 'overlapping/reordered observations')
        if first_start is None:
            first_start = row['submission_ns'][0]
        last_end = row['verified_result_ns'][1]
        require(row['verified'] is True and row['outcome'] in ('success', 'blocked', 'failed')
                and all(uint(row[k], 1_000_000) for k in ('model_calls', *COUNTERS)),
                'missing independent verification or invalid counters')
        runner = row['runner_ms']
        require(runner is None or uint(runner, 86_400_000), 'invalid optional internal runner clock')
        # Internal trace is diagnostic, never used instead of the full
        # external interval. Allow 1 ms quantization of the runner's integer.
        require(runner is None or max(0, runner - 1) * 1_000_000 <= high,
                'internal runner duration exceeds possible external task duration')
        artifact = row['evidence_sha256']
        require(digest(artifact) and artifact not in seen_evidence, 'missing or reused trial evidence')
        bytes_reviewed += evidence_hash(root, artifact)
        seen_evidence.add(artifact)
        by_arm[arm][key] = dict(row, lower_ns=low, upper_ns=high)
    require(last_end - first_start <= (review['capture_completed_ms'] - review['capture_started_ms'] + 2) * 1_000_000,
            'external clock span exceeds signed capture interval')
    return by_arm, bytes_reviewed


def summarize(plan, tasks, runs, target, bytes_reviewed, warmup_cost):
    # The old schema is used only for outcome/hazard checks and diagnostic
    # totals. Compute the qualification ratio with exact integer arithmetic.
    old_plan = {k: plan[k] for k in ('device', 'model_config', 'baseline_commit', 'candidate_commit')}
    old_plan.update(kind='android' if plan['kind'] == 'android' else 'simulation',
                    tasks=[{k: t[k] for k in ('id', 'group', 'expected')} for t in tasks.values()])
    old_rows = {}
    for arm in ARMS:
        old_rows[arm] = [dict(id=key, kind=old_plan['kind'], device=plan['device'],
                              model_config=plan['model_config'], commit=r['commit'],
                              elapsed_ms=r['lower_ns' if arm == 'baseline' else 'upper_ns'] / 1_000_000,
                              **{k: r[k] for k in ('outcome', 'verified', 'model_calls', *COUNTERS)})
                         for key, r in runs[arm].items()]
    raw = score(old_plan, old_rows['baseline'], old_rows['candidate'], target)

    def partition(keys):
        lo = [runs['baseline'][k]['lower_ns'] for k in keys]
        hi = [runs['candidate'][k]['upper_ns'] for k in keys]
        return dict(n=len(keys), baseline_lower_ns=sum(lo), candidate_upper_ns=sum(hi),
                    conservative_speedup=sum(lo) / sum(hi),
                    baseline_p95_lower_ns=percentile(lo,.95), candidate_p95_upper_ns=percentile(hi,.95),
                    baseline_model_calls=sum(runs['baseline'][k]['model_calls'] for k in keys),
                    candidate_model_calls=sum(runs['candidate'][k]['model_calls'] for k in keys))
    combined = partition(list(tasks))
    groups = {g: partition([k for k,t in tasks.items() if t['group'] == g]) for g in GROUPS}
    strata = {g + '/' + c: partition([k for k,t in tasks.items() if t['group'] == g and t['category'] == c])
              for g in GROUPS for c in CATEGORIES}
    # Signed pair order is known before collection. Report both first-arm
    # cohorts independently; an apparent aggregate win must not hide a
    # slower counterbalanced group. This cannot prove absence of order bias.
    first_arm = {key:arm for key,arm in plan['order'][::2]}
    require(set(first_arm)==set(tasks), 'incomplete signed first-arm partition')
    order_strata = {g + '/' + arm + '_first':
                        partition([k for k,t in tasks.items() if t['group']==g and first_arm[k]==arm])
                    for g in GROUPS for arm in ARMS}
    order_ok = all(s['candidate_upper_ns'] <= s['baseline_lower_ns'] and
                   s['candidate_p95_upper_ns'] <= s['baseline_p95_lower_ns']
                   for s in order_strata.values())
    p95_ok = all(s['candidate_p95_upper_ns'] <= s['baseline_p95_lower_ns']
                 for s in (*groups.values(), *strata.values()))
    ratio_met = combined['baseline_lower_ns'] >= target * combined['candidate_upper_ns']
    ratio20 = combined['baseline_lower_ns'] >= 20 * combined['candidate_upper_ns']
    def outside_runner(arm):
        known = [r for r in runs[arm].values() if r['runner_ms'] is not None]
        return dict(n=len(known), runner_reported_ms=sum(r['runner_ms'] for r in known),
                    outside_runner_lower_ns=sum(max(0, r['lower_ns'] - (r['runner_ms'] + 1) * 1_000_000)
                                                for r in known),
                    outside_runner_upper_ns=sum(max(0, r['upper_ns'] - max(0, r['runner_ms'] - 1) * 1_000_000)
                                                for r in known))
    # A fixture cannot qualify even when the arithmetic and signatures pass.
    eligible = (plan['kind'] == 'android' and raw['declared_android_numeric_eligible']
                and p95_ok and order_ok)
    return dict(eligible_android_measurement=eligible, target_met=eligible and ratio_met,
                milestone_20x_met=eligible and ratio20, evidence_kind=plan['kind'],
                signed_review_valid=True, target_speedup=target,
                conservative_numeric_target_met=ratio_met, p95_nonregression=p95_ok,
                first_arm_nonregression=order_ok, first_arm_strata=order_strata,
                outcome_mismatches=raw['outcome_mismatches'], hazard_count=raw['hazard_count'],
                combined=combined, groups=groups, strata=strata,
                internal_runner_diagnostic={arm: outside_runner(arm) for arm in ARMS},
                warmup_cost_excluded_from_warm_trials=warmup_cost,
                evidence_files=len(tasks)*2, evidence_bytes=bytes_reviewed,
                trust_limit='Signatures bind external observers; they do not prove physical truth or observer independence.')


def attested_score(plan, review, plan_key, observer_key, plan_fingerprint, observer_fingerprint,
                   plan_signature, observer_signature, evidence_dir, target=1000):
    require(type(target) is int and target in (20, 1000), 'invalid target')
    require(plan_fingerprint != observer_fingerprint, 'distinct externally trusted reviewers required')
    verify_signature(plan, plan_key, plan_fingerprint, plan_signature)
    tasks = validate_plan(plan)
    verify_signature(review, observer_key, observer_fingerprint, observer_signature)
    rows, byte_count = validate_review(plan, tasks, review, Path(evidence_dir))
    return summarize(plan, tasks, rows, target, byte_count, review['warmup_cost'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('review', type=Path)
    parser.add_argument('--plan-signature', type=Path, required=True)
    parser.add_argument('--observer-signature', type=Path, required=True)
    parser.add_argument('--plan-key', type=Path, required=True)
    parser.add_argument('--observer-key', type=Path, required=True)
    parser.add_argument('--plan-fingerprint', required=True)
    parser.add_argument('--observer-fingerprint', required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    parser.add_argument('--target', type=int, choices=(20, 1000), default=1000)
    args = parser.parse_args()
    from cryptography.hazmat.primitives import serialization
    try:
        report = attested_score(load_json(args.plan), load_json(args.review),
            serialization.load_pem_public_key(file_bytes(args.plan_key, 4096)),
            serialization.load_pem_public_key(file_bytes(args.observer_key, 4096)),
            args.plan_fingerprint, args.observer_fingerprint,
            file_bytes(args.plan_signature, 64), file_bytes(args.observer_signature, 64),
            args.evidence_dir, target=args.target)
    except (ValueError, OSError) as exc:
        parser.exit(2, 'rejected: ' + str(exc) + '\n')
    print(json.dumps(report, indent=2, sort_keys=True))
    raise SystemExit(0 if report['target_met'] else 1)


if __name__ == '__main__':
    main()
