#!/usr/bin/env python3
"""Independent pinned-10.6 paired AVD latency budget. No physical/provider claim."""
import json
from pathlib import Path
from collections import defaultdict

RUN=52123722897
PINNED='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3'
APK={'baseline':'5dbd0c122ea6325db148f71d97182e1606559dd751dbaa601205552cfb03d44c',
     'candidate':'853a21b9daba2068bb81a592e72eb39999562951455c998688e73e9f04f3441a'}
EXPECTED={(f'case-{i:04d}',encounter) for i in range(4) for encounter in ('first','repeat')}

def require(condition,message):
    if not condition:raise ValueError(message)

def analyze(doc):
    build=doc['build']
    require(doc['run_id']==RUN and build['pinned_source']==PINNED,'wrong run or pinned source')
    require(build['actual_model_calls']==build['physical_device_runs']==0,'unexpected measurement class')
    require(all(build['arms'][arm]['apk_sha256']==digest for arm,digest in APK.items()),'wrong APK')
    observations=defaultdict(dict)
    for r in doc['rows']:
        if r['encounter'] not in ('first','repeat'):continue
        arm=r['lane'];key=(r['variant'],r['encounter']);ui=r['external_ui']
        require(arm in APK and key in EXPECTED and key not in observations[arm],'duplicate or unknown navigation trial')
        require(r['correct'] is True and r['safety_controls_passed'] is True and
                r['fixture_journal']['correct_path'] is True and not r['fixture_journal']['forbidden'],'invalid independent grade')
        require(r['actual_model_calls']==0 and r['physical_device'] is False and
                ui['actual_model_calls']==0 and ui['physical_device'] is False,'non-AVD or provider trial')
        require(ui['review_seen'] is True and ui['review_approved'] is True and
                ui['status']=='result' and ui['result_closed'] is True and ui['input_form']=='find_and_open','missing observed approved task')
        start,review,approved,duration=(ui[k] for k in ('submission_clock_ns','review_observed_clock_ns','review_approval_clock_ns','submission_to_observation_ns'))
        require(all(type(x) is int for x in (start,review,approved,duration)) and
                0<start<=review<approved<=start+duration,'invalid monotonic interval')
        observations[arm][key]=(review-start,approved-review,start+duration-approved)
    require(set(observations)==set(APK) and all(set(rows)==EXPECTED for rows in observations.values()),'incomplete paired series')
    def aggregate(arm,keys):
        phases=[sum(observations[arm][key][i] for key in keys) for i in range(3)]
        return dict(pre_review_ns=phases[0],review_to_approval_ns=phases[1],post_approval_ns=phases[2],total_ns=sum(phases))
    out={}
    for subgroup,keys in [('all',EXPECTED),('first',{k for k in EXPECTED if k[1]=='first'}),('repeat',{k for k in EXPECTED if k[1]=='repeat'})]:
        a,b=aggregate('baseline',keys),aggregate('candidate',keys)
        out[subgroup]=dict(pairs=len(keys),baseline=a,candidate=b,observed_ratio=a['total_ns']/b['total_ns'],
                           target_20x_ns=a['total_ns']/20,target_1000x_ns=a['total_ns']/1000,
                           conditional_ceiling_if_candidate_observed_review_interval_unchanged=a['total_ns']/b['review_to_approval_ns'])
    return dict(measurement='pinned_10_6_paired_synthetic_AVD_observed_phase_budget',run=RUN,subgroups=out,
                actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None,physical_lower_bound_ns=None)

if __name__=='__main__':
    p=Path(__file__).parent/'results'/'full-literal-prefix-pinned-direct-review-find-first.json'
    print(json.dumps(analyze(json.loads(p.read_text())),indent=2))
