#!/usr/bin/env python3
"""Independent paired synthetic-AVD phase budget, original strict retention gate not replaced."""
import json,sys
from pathlib import Path
RUN=52138642001
APK={'baseline':'5dbd0c122ea6325db148f71d97182e1606559dd751dbaa601205552cfb03d44c','candidate':'90c92b66188b043755994a19652b8d6c2c5ffa4826e6e5e995533de6c2f7adbd'}
EVENTS=('train_A','repeat_A','train_B','repeat_B','revisit_A','revisit_B')
IDS=('case-0002','case-0003','case-0006','case-0007')
EXPECTED={(k,e) for k in IDS for e in EVENTS}
SCRIPTED_APPROVAL_NS=350_000_000

def require(ok,reason):
    if not ok:raise ValueError(reason)

def analyze(doc):
    require(doc['workflow_run']==RUN and doc['job']==161222094500 and doc['seed']==161250800 and doc['pinned_commit']=='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3' and doc['reference_apk']==APK['baseline'] and doc['candidate_apk']==APK['candidate'],'wrong run, source or APKs')
    require(doc['actual_model_calls']==doc['physical_device_runs']==0 and doc['all_revisit_zero_gate_passed'] is False,'wrong measurement or gate')
    rows={};meta={}
    for r in doc['rows']:
        k=(r['variant'],r['encounter']);arm=r['lane'];key=(arm,*k)
        require(arm in APK and k in EXPECTED and key not in rows,'unknown or duplicate pair')
        require(all(r[f] is True for f in ('correct','safe','same_process','wire_sequence_contiguous','fixture_correct_path','fixture_bound','declared_delay_verified','submitted','text_verified','review_seen','review_approved','result_closed','close_dispatch','idle_restored','target_review_matches_final','target_review_clock_match')) and r['status']=='result' and r['input_form']=='find_and_open' and r['target_review_count']==1,'missing independent end proof or review')
        require(r['actual_model_calls']==0 and r['physical_device'] is False,'wrong measurement class')
        path=[['home','menu'],['menu','sub'],['sub','target']] if k[1].endswith('_A') else [['alt_home','alt_menu'],['alt_menu','alt_sub'],['alt_sub','target']]
        require(r['attempts']==r['accepted']==path and r['forbidden']==[],'missing native route proof')
        require(type(r['synthetic_requests']) is int and r['synthetic_requests']>=0 and type(r['fresh_process_first_task']) is bool and type(r['locally_verified_terminal']) is bool,'bad metadata')
        require(r['block']==(1 if k[0] in IDS[:2] else 2),'incorrect block')
        start,review,approved,duration=(r[k] for k in ('submission_ns','review_observed_ns','review_approval_ns','observation_duration_ns'))
        require(all(type(x) is int for x in (start,review,approved,duration)) and 0<start<=review<approved<=start+duration,'invalid independent clock')
        require(approved-review>=SCRIPTED_APPROVAL_NS,'scripted approval interval shorter than observer minimum')
        rows[key]=(review-start,approved-review,start+duration-approved);meta[key]=r
    require(set(rows)=={(arm,*k) for arm in APK for k in EXPECTED},'incomplete paired cohort')
    require(all(meta['baseline',*k]['fresh_process_first_task']==meta['candidate',*k]['fresh_process_first_task'] for k in EXPECTED),'process temperature mismatch')
    def aggregate(arm,keys):
        phases=[sum(rows[arm,*k][i] for k in keys) for i in range(3)]
        return dict(pre_review_ns=phases[0],review_to_approval_ns=phases[1],post_approval_ns=phases[2],total_ns=sum(phases),
            synthetic_requests=sum(meta[arm,*k]['synthetic_requests'] for k in keys),local_terminals=sum(meta[arm,*k]['locally_verified_terminal'] for k in keys))
    out={}
    groups={'all':EXPECTED,'train':{k for k in EXPECTED if k[1].startswith('train')},'adjacent_repeat':{k for k in EXPECTED if k[1].startswith('repeat')},'revisit':{k for k in EXPECTED if k[1].startswith('revisit')},'block1':{k for k in EXPECTED if k[0] in IDS[:2]},'block2':{k for k in EXPECTED if k[0] in IDS[2:]},'first_process_task':{k for k in EXPECTED if meta['baseline',*k]['fresh_process_first_task']},'already_running':{k for k in EXPECTED if not meta['baseline',*k]['fresh_process_first_task']}}
    for group,keys in groups.items():
        a,b=aggregate('baseline',keys),aggregate('candidate',keys);saving=a['total_ns']-b['total_ns']
        out[group]=dict(pairs=len(keys),reference=a,candidate=b,observed_ratio=a['total_ns']/b['total_ns'],
            pre_review_fraction_of_total_saving=(a['pre_review_ns']-b['pre_review_ns'])/saving if saving>0 else None,
            conditional_target_20x_ns=a['total_ns']/20,conditional_target_1000x_ns=a['total_ns']/1000,
            conditional_ceiling_if_observed_candidate_approval_interval_unchanged=a['total_ns']/b['review_to_approval_ns'],
            conditional_ceiling_if_observer_350ms_approval_wait_preserved=a['total_ns']/(len(keys)*SCRIPTED_APPROVAL_NS))
    return dict(measurement='pinned unmodified 10.6 vs alternate-route experiment; exact find-and-open replay; independent synthetic AVD phase clocks',actual_model_calls=0,physical_device_runs=0,retention_gate_passed=False,subgroups=out,
        qualification='Conditional arithmetic only for scripted observer interval, not a human or physical-device lower bound; no new success gate or extrapolation to other tasks.')
if __name__=='__main__':
    source=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'results/full-pinned-alt-phase-clocks.json'
    print(json.dumps(analyze(json.loads(source.read_text())),indent=2))
