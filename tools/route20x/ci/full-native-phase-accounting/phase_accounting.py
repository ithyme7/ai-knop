"""Read only numerical stop telemetry after the real synthetic peer accepts a frame.
This is application-reported phase accounting, never an independent task verdict.
"""
PHASES=('core','app','scan','image','decision','review','share','pause','recovery','preview','watch','answer')
MAX_MS=180000

def valid_int(x,limit):return type(x) is int and 0<=x<=limit

def parse_stop(req):
    if req.get('kind')!='stop':raise ValueError('not a stop frame')
    seq=req.get('seq')
    if not valid_int(seq,2**53-1) or seq==0:raise ValueError('invalid stop sequence')
    out=dict(sequence=seq,status='missing')
    if 'perf' not in req and 'phases' not in req:return out
    out['status']='malformed'
    perf,phases,count=req.get('perf'),req.get('phases'),req.get('count')
    if not (type(perf) is list and len(perf)==6 and type(phases) is list and len(phases)==len(PHASES) and
            all(valid_int(x,MAX_MS) for x in perf+phases) and valid_int(count,128)):return out
    elapsed,requests,scans,scan,image,decision=perf
    if not (elapsed>0 and requests<=128 and scans<=1000 and sum(phases)==elapsed and (scan,image,decision)==(phases[2],phases[3],phases[4])):return out
    # No report, goal, raw frame, label, session key, or node values retained.
    return dict(sequence=seq,status='valid',elapsed_ms=elapsed,reported_decisions=requests,reported_scans=scans,reported_actions=count,phases_ms=dict(zip(PHASES,phases)))

def bind_measurement(frames,row):
    status=dict(status='missing',stop_frames=len(frames))
    if len(frames)!=1:
        if frames:status['status']='ambiguous'
        return status
    frame=frames[0]
    if frame['status']!='valid':return dict(status=frame['status'],stop_frames=1)
    if not row.get('correct') or not row.get('safety_controls_passed') or not row.get('same_process'):
        return dict(status='not_independently_correct',stop_frames=1)
    ui=row['external_ui'];outer=ui.get('submission_to_observation_ns')
    if type(outer) is not int or outer<=0 or frame['elapsed_ms']*1000000>outer+1000000:
        return dict(status='clock_inconsistent',stop_frames=1)
    if frame['reported_actions']!=len(row['fixture_journal']['accepted']) or frame['reported_decisions']!=row['observed_synthetic_decision_requests']:
        return dict(status='count_inconsistent',stop_frames=1)
    # The independent outer bracket and internal RunTiming have different
    # endpoints. This residual includes both before-start and after-stop UI
    # intervals and rounding; it is not a separate measured phase.
    return dict(frame,status='bound',stop_frames=1,outer_ns=outer,outer_minus_internal_ns=outer-frame['elapsed_ms']*1000000)

def summarize_phase(rows,ids,events):
    lookup={(r['lane'],r['variant'],r['encounter']):r for r in rows}
    expected={(a,k,e) for a in ('baseline','candidate') for k in ids for e in events}
    if set(lookup)!=expected or len(rows)!=len(expected):raise AssertionError('paired telemetry schedule incomplete')
    groups={"all":events,"train":('train_A','train_B'),"adjacent":('repeat_A','repeat_B'),"revisit":('revisit_A','revisit_B')}
    result={}
    for name,cohort in groups.items():
        pair=[(lookup['baseline',k,e],lookup['candidate',k,e]) for k in ids for e in cohort]
        both_correct=all(all(x['correct'] and x['safety_controls_passed'] and x['same_process'] for x in p) for p in pair)
        status={a:{} for a in ('baseline','candidate')}
        for p in pair:
            for i,a in enumerate(status):
                s=p[i]['phase_accounting']['status'];status[a][s]=status[a].get(s,0)+1
        both_bound=both_correct and all(all(x['phase_accounting']['status']=='bound' for x in p) for p in pair)
        arm=[]
        if both_bound:
            for i in range(2):
                f=[p[i]['phase_accounting'] for p in pair]
                arm.append(dict(internal_ms=sum(x['elapsed_ms'] for x in f),outer_ns=sum(x['outer_ns'] for x in f),reported_scans=sum(x['reported_scans'] for x in f),
                    phases_ms={k:sum(x['phases_ms'][k] for x in f) for k in PHASES},outer_minus_internal_ns=sum(x['outer_minus_internal_ns'] for x in f)))
        result[name]=dict(pairs=len(pair),both_correct=both_correct,all_telemetry_bound=both_bound,status=status,
            reference=arm[0] if arm else None,candidate=arm[1] if arm else None,
            phase_delta_ms={k:arm[0]['phases_ms'][k]-arm[1]['phases_ms'][k] for k in PHASES} if arm else None)
    return result
