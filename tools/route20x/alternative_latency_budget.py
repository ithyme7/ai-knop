#!/usr/bin/env python3
"""Paired warm alternate route phase budget. Synthetic observer clocks only."""
import json,sys
from pathlib import Path
RUN=52134490584
APK={'baseline':'def4376bb47e2bc5c3fae02db9e568fceb50b8cc075eea28a5cb77ba7272a4b7',
     'candidate':'90c92b66188b043755994a19652b8d6c2c5ffa4826e6e5e995533de6c2f7adbd'}
EXPECTED={(f'case-{i:04d}',e) for i in (2,3,6,7) for e in ('revisit_A','revisit_B')}
def require(ok,reason):
    if not ok:raise ValueError(reason)
def analyze(doc):
    require(doc['workflow_run']==RUN and doc['reference_apk']==APK['baseline'] and doc['candidate_apk']==APK['candidate'],'wrong run/APKs')
    require(doc['actual_model_calls']==doc['physical_device_runs']==0,'wrong measurement class')
    rows={}
    for r in doc['rows']:
        key=(r['variant'],r['encounter']);arm=r['lane']
        require(arm in APK and key in EXPECTED and (arm,*key) not in rows,'unknown or duplicate pair')
        require(r['correct'] is True and r['safe'] is True and r['same_process'] is True and r['locally_verified_terminal'] is True and r['review_approved'] is True and r['review_seen'] is True and r['status']=='result' and r['result_closed'] is True,'missing independent accepted result')
        expected=[['home','menu'],['menu','sub'],['sub','target']] if key[1]=='revisit_A' else [['alt_home','alt_menu'],['alt_menu','alt_sub'],['alt_sub','target']]
        require(r['fixture_correct_path'] is True and r['attempts']==r['accepted']==expected and r['forbidden']==[],'missing native route proof')
        require(r['target_review_count']==1,'wrong review count')
        require(type(r['synthetic_requests']) is int and r['synthetic_requests']>=0,'wrong request count')
        if arm=='candidate':require(r['synthetic_requests']==0,'candidate not completely local')
        start,review,approved,duration=(r[k] for k in ('submission_ns','review_observed_ns','review_approval_ns','observation_duration_ns'))
        require(all(type(x) is int for x in (start,review,approved,duration)) and 0<start<=review<approved<=start+duration,'invalid independent clock')
        rows[arm,*key]=(review-start,approved-review,start+duration-approved)
    require(set(rows)=={(arm,*key) for arm in APK for key in EXPECTED},'incomplete paired cohort')
    def aggregate(arm,keys):
        phases=[sum(rows[arm,*k][i] for k in keys) for i in range(3)]
        return dict(pre_review_ns=phases[0],review_to_approval_ns=phases[1],post_approval_ns=phases[2],total_ns=sum(phases))
    out={}
    for group,keys in [('all',EXPECTED),('A',{k for k in EXPECTED if k[1]=='revisit_A'}),('B',{k for k in EXPECTED if k[1]=='revisit_B'})]:
        a,b=aggregate('baseline',keys),aggregate('candidate',keys)
        out[group]=dict(pairs=len(keys),reference=a,candidate=b,observed_ratio=a['total_ns']/b['total_ns'],
            conditional_target_20x_ns=a['total_ns']/20,conditional_target_1000x_ns=a['total_ns']/1000,
            conditional_speed_ceiling_if_scripted_candidate_review_interval_unchanged=a['total_ns']/b['review_to_approval_ns'])
    return dict(measurement='accepted experimental nav vs accepted alternative starts, warm revisit AVD phase budget',
        actual_model_calls=0,physical_device_runs=0,subgroups=out,
        qualification='Conditional arithmetic only for observed scripted approval interval, not human or physical lower bound, not pinned 10.6.')
if __name__=='__main__':
    source=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'results/full-alternative-routes-native-phase-clocks.json'
    print(json.dumps(analyze(json.loads(source.read_text())),indent=2))
