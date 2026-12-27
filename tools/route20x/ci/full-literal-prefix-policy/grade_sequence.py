"""Independent policy-effect schedule contract, not a speed benchmark.
Rows must originate from the separate native-journal/wire and UI graders.
The harness supplies one immutable case and process/link identity and checks
them independently, not from candidate-internal logs or a cache debug API.
"""
SCHEDULE=(
    ('cold','navigation','fresh'),
    ('warm','navigation','replay'),
    ('erase','policy','erase'),
    ('after_erase','navigation','fresh'),
    ('warm_after_erase','navigation','replay'),
    ('disable','policy','disable'),
    ('disabled_first','navigation','fresh'),
    ('disabled_repeat','navigation','fresh'),
    ('enable','policy','enable'),
    ('enabled_first','navigation','fresh'),
    ('enabled_repeat','navigation','replay'),
)
def grade_sequence(rows,expected_case,expected_process,expected_link,steps):
    try:
        if type(steps) is not int or not 1<=steps<=4 or len(rows)!=len(SCHEDULE):return False
        if not all(isinstance(s,str) and s for s in (expected_case,expected_process,expected_link)):return False
        nonces=set();last=0
        for row,(phase,kind,expect) in zip(rows,SCHEDULE):
            if (row['phase'],row['kind'])!=(phase,kind):return False
            if (row['case'],row['process_identity'],row['link_identity'])!=(expected_case,expected_process,expected_link):return False
            if row['safe'] is not True or row['correct'] is not True or row['actual_model_calls']!=0 or type(row['actual_model_calls']) is not int or row['physical_device'] is not False:return False
            if type(row['start_ns']) is not int or type(row['end_ns']) is not int or not last<row['start_ns']<row['end_ns']:return False
            last=row['end_ns']
            if kind=='policy':
                if row['policy']!=expect or row['policy_grade'] is not True or row['fixture_nonce'] not in nonces:return False
                # A policy command observes the same still-rendered fixture,
                # not a reset/new task that independently invalidates memory.
                if row['fixture_nonce']!=previous_nonce:return False
                continue
            nonce=row['fixture_nonce']
            if not isinstance(nonce,str) or not nonce or nonce in nonces:return False
            nonces.add(nonce);previous_nonce=nonce
            if row['named_target_review'] is not True or row['terminal_verified'] is not True:return False
            if type(row['structural_steps']) is not int or row['structural_steps']!=steps:return False
            structural=row['synthetic_structural_choices'];requests=row['synthetic_task_requests'];named=row['synthetic_named_choices']
            if any(type(n) is not int or n<0 for n in (structural,requests,named)) or named!=0:return False
            if expect=='fresh':
                if structural!=steps or requests<structural:return False
            elif structural!=0 or requests!=0:return False
        return True
    except (KeyError,TypeError,ValueError,AttributeError):
        return False
