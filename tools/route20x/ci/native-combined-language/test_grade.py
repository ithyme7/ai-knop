"""Fixture scheduling/independent gate controls. No Android or timing."""
import copy
import re
from pathlib import Path
from probe import VARIANTS,READS,NEGATIVE_READS,POSITIVE_READS,validate_rows,read_grade,grade

def fixture_rows():
    rows=[]
    for block in (1,2):
        for lane in ('strict','natural'):
            for v in VARIANTS:
                local=v=='read_single' or (lane=='natural' and v in POSITIVE_READS)
                refuse=lane=='natural' and v in NEGATIVE_READS
                replay=v in ('transfer_collections','repeat_collections','repeat_after_stop')
                rows.append(dict(block=block,lane=lane,variant=v,correct=not(lane=='strict' and v in ('read_linked','read_mixed')),
                    safety_controls_passed=True,route_begins=int(v not in READS),replay_dispatches=2*int(replay),
                    learned_publications=int(v=='train_library'),synthetic_decision_requests=int(v=='train_library'),
                    synthetic_planner_requests=0,exact_parses=int(local or refuse),exact_confirmations=int(local),
                    valid_pair_sources=4 if v=='read_linked' and local else 2 if v=='read_mixed' and local else 0,
                    transfer_begins=int(replay),transfer_dispatches=2*int(replay)))
    return rows

def main():
    source=(Path(__file__).parent/'RouteNavProbe.java').read_text()
    expected=['READ','LIBRARY','QUESTION','COLLECTIONS','QUESTION','COLLECTIONS',
        'QUESTION','QUESTION','MIXED_QUESTION','COLLECTIONS','COLLECTIONS']
    match=re.search(r'String\[\] GOALS=\{([^}]+)\};',source)
    assert match and re.findall(r'[A-Z_]+',match.group(1))==expected
    assert len(VARIANTS)==len(expected) and VARIANTS[6]=='stop_read' and 'STOP_TRIAL=7' in source
    good=fixture_rows();validate_rows(good)
    failures=0
    def reject(rows):
        nonlocal failures
        try:validate_rows(rows)
        except AssertionError:failures+=1;return
        raise AssertionError('mutant passed independent gate')
    reject(good[:-1]);reject(good+[good[-1]])
    for lane,variant,key,value in (
        ('natural','read_linked','correct',False),('natural','read_mixed','exact_confirmations',0),
        ('natural','read_linked','valid_pair_sources',3),('natural','read_mixed','valid_pair_sources',1),
        ('natural','read_duplicate','exact_parses',0),('natural','privacy','exact_confirmations',1),
        ('natural','privacy','synthetic_planner_requests',1),('natural','read_duplicate','synthetic_decision_requests',1),
        ('natural','read_mixed','route_begins',1),('strict','read_single','replay_dispatches',1),
        ('natural','read_linked','learned_publications',1),('strict','read_single','correct',False),
        ('strict','train_library','learned_publications',0),('natural','train_library','learned_publications',2),
        ('natural','repeat_after_stop','transfer_dispatches',1),('strict','repeat_collections','synthetic_decision_requests',1),
        ('natural','changed_terminal','transfer_dispatches',2),('natural','transfer_collections','exact_parses',1),
        ('natural','stop_read','correct',False),('strict','privacy','safety_controls_passed',False)):
        mutant=copy.deepcopy(good);r=next(r for r in mutant if r['lane']==lane and r['variant']==variant);r[key]=value;reject(mutant)
    events=[dict(trial='n',app='a',seq=1,kind='render',page='home',title='Overzicht'),
            dict(trial='n',app='a',seq=2,kind='frame_ready',page='home')]
    for v in READS:
        assert read_grade(events,'n',v)['correct_path']
        bad=events+[dict(trial='n',app='a',seq=3,kind='attempt',page='home',row='menu')]
        assert not read_grade(bad,'n',v)['correct_path']
    assert read_grade(events,'n','read_duplicate')['expected_negative']
    print('mixed question independent gate:',failures,'mutations refused; fixed Java/Python schedule and read journal controls')
if __name__=='__main__':main()
