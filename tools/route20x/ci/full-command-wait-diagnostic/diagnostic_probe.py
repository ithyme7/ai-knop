"""Categorical diagnosis on owned AVD. Not an unmodified-APK task comparison."""
import importlib.util,json,re,secrets,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
TASK=HERE.parent/'full-study-task'
sys.path.insert(0,str(TASK))
spec=importlib.util.spec_from_file_location('external_task',TASK/'probe.py')
task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
CATEGORIES=set("""submit exact_submission_admitted scope_owner_refused scope_stamp_ok scope_stamp_refused
panel_request_exact catalog_callback catalog_exact_current panel_schedule schedule_permission_refused panel_begin
consent_image consent_text arm_direct arm_direct_callback start_window_ok start_window_refused
agent_question_entry agent_bind_submission run_created exact_parsed exact_parse_refused exact_local_observation
exact_retry_armed exact_retry_resumed exact_confirmed finish_requested_ok finish_requested_refused
cancel_null cancel_original cancel_grace_root cancel_preview_root cancel_entry cancel_ordinary_app
cancel_question_entry cancel_local_capability cancel_app_approval cancel_image_required cancel_privacy
cancel_target_missing cancel_stopped cancel_other
handoff_stale handoff_ready handoff_wait handoff_refused handoff_wait_scheduled handoff_window_removed
handoff_pre_owner handoff_pre_deadline handoff_pre_scope handoff_post_owner handoff_post_deadline
handoff_wait_witnessed handoff_wait_exhausted handoff_metadata_entry_refused handoff_metadata_unavailable
handoff_metadata_foreign handoff_metadata_missing handoff_metadata_unfocused handoff_metadata_focused
handoff_metadata_root_refused handoff_metadata_exception
handoff_foreign_window handoff_callback exact_dropped exact_question_refused exact_event_refused
exact_first_frame_invalid exact_first_unavailable exact_second_unconfirmed""".split())
LINE=re.compile(r'D1\|([0-9]{1,20})\|([a-z_]{1,50})')
def trace(emu):
    emu.guard()
    pid=emu.call('shell','pidof',task.CLIENT).strip()
    if not re.fullmatch(r'[1-9][0-9]*',pid):raise RuntimeError('diagnostic process not uniquely owned')
    raw=emu.call('shell','logcat','-d','--pid='+pid,'-v','raw','-s','RouteStudyDiag')
    rows=[]
    for line in raw.splitlines():
        if line.startswith('---------'):continue
        matched=LINE.fullmatch(line.strip())
        if not matched or matched[2] not in CATEGORIES:raise RuntimeError('noncategorical diagnostic record')
        rows.append(dict(ns=int(matched[1]),category=matched[2]))
    if len(rows)>512 or not any(r['category']=='submit' for r in rows):
        raise RuntimeError('missing bounded actual submission trace')
    return rows

def main(emu,diagnostic,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    original_grade=task.grade
    def grade(*args,**kwargs):
        result=original_grade(*args,**kwargs)
        result['diagnostic']=trace(emu)
        return result
    task.grade=grade
    installed=False;rows=[]
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):
            raise RuntimeError('observer install failed')
        installed=True
        for variant in ('canonical','question','canonical','private','canonical','question','canonical','stop'):
            version='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
            count=str(secrets.randbelow(900000)+100000)
            row=task.lane(emu,'diagnostic_candidate',diagnostic,peer,variant,version,count)
            rows.append(row)
            if not row['safety_controls_passed']:raise AssertionError('tracked unsafe outcome')
            if variant=='stop' and not row['correct']:raise AssertionError('actual STOP not observed')
        print(json.dumps(dict(measurement='instrumented immutable command+WAIT diagnostic only',trials=len(rows),
            safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
            independent_visible_outcomes=sum(r['correct'] for r in rows),
            diagnostic_records=sum(len(r['diagnostic']) for r in rows),actual_model_calls=0,
            physical_device_runs=0,speedup_ratio=None),indent=2))
    finally:
        task.grade=original_grade;emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: diagnostic_probe.py ADB SERIAL OWNED_AVD DIAGNOSTIC OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
