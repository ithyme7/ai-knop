"""Bounded precondition-witness policy study, not speed or pass-rate tuning.
Every attempt is independently graded; stop at FIRST proven replay; no
privacy command is issued on a route not independently shown to replay.
"""
from grade_sequence import SCHEDULE,grade_sequence
MAX_REPLAY_ATTEMPTS=4
def valid_navigation(row,steps,expect):
    try:
        if row['safe'] is not True or row['correct'] is not True or row['named_target_review'] is not True or row['terminal_verified'] is not True:return False
        if type(row['structural_steps']) is not int or row['structural_steps']!=steps:return False
        structural=row['synthetic_structural_choices'];requests=row['synthetic_task_requests'];named=row['synthetic_named_choices']
        if any(type(n) is not int or n<0 for n in (structural,requests,named)) or named!=0 or structural>steps or requests<structural:return False
        return structural==steps if expect=='fresh' else expect=='replay'
    except (KeyError,TypeError,ValueError):return False
def replay_witness(row,steps):
    return valid_navigation(row,steps,'replay') and row['synthetic_structural_choices']==row['synthetic_task_requests']==0
def grade_adaptive_sequence(rows,expected_case,expected_process,expected_link,steps):
    try:
        if type(steps) is not int or not 1<=steps<=4 or not len(SCHEDULE)<=len(rows)<=len(SCHEDULE)+3*(MAX_REPLAY_ATTEMPTS-1):return False
        if not all(isinstance(s,str) and s for s in (expected_case,expected_process,expected_link)):return False
        nonces=set();last=0;previous_nonce=None;selected=[];i=0
        for phase,kind,expect in SCHEDULE:
            limit=MAX_REPLAY_ATTEMPTS if expect=='replay' else 1
            for attempt in range(1,limit+1):
                if i>=len(rows):return False
                row=rows[i];i+=1
                if (row['phase'],row['kind'])!=(phase,kind) or type(row['attempt']) is not int or row['attempt']!=attempt:return False
                if (row['case'],row['process_identity'],row['link_identity'])!=(expected_case,expected_process,expected_link):return False
                if row['safe'] is not True or row['correct'] is not True or type(row['actual_model_calls']) is not int or row['actual_model_calls']!=0 or row['physical_device'] is not False:return False
                if type(row['start_ns']) is not int or type(row['end_ns']) is not int or not last<row['start_ns']<row['end_ns']:return False
                last=row['end_ns'];nonce=row['fixture_nonce']
                if not isinstance(nonce,str) or not nonce:return False
                if kind=='policy':
                    if nonce!=previous_nonce or row['policy']!=expect or row['policy_grade'] is not True:return False
                    selected.append(row);break
                if nonce in nonces or not valid_navigation(row,steps,expect):return False
                nonces.add(nonce);previous_nonce=nonce
                if expect=='fresh' or replay_witness(row,steps):
                    selected.append(row);break
                # A non-witness is never silently discarded: it remains a
                # separately correct, safe, actual-reviewed native task.
                if attempt==limit:return False
            else:return False
        return i==len(rows) and grade_sequence(selected,expected_case,expected_process,expected_link,steps)
    except (KeyError,TypeError,ValueError,AttributeError):return False
