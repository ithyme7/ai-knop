import copy,unittest
from grade_policy import grade_policy,POLICIES,policy_rejection_reason
def sample(policy='erase'):
    b=[dict(trial='nonce',case_id='case-0001',app='a',seq=i,elapsed_realtime_ns=10*i,kind=k,page='home',title='Start',generation=1,focused=True) for i,k in enumerate(('render','frame_ready'),1)]
    report=dict(initial_overlay=True,editor_open=True,actual_task_submitted=True,text_verified=True,idle_restored=True,
        route_policy_acknowledged=True,policy_ack_channel='notification',review_seen=False,review_approved=False,variant='policy-'+policy,route_policy=policy,
        status='policy_ack',policy_observation_clock_ns=90,submission_clock_ns=100,submission_to_observation_ns=30,policy_ack_clock_ns=120,
        ui_state_first_seen_ns={'notification_route_policy_'+policy:20},actual_model_calls=0,physical_device=False,
        late_observed_task_requests=0)
    return [policy,b,copy.deepcopy(b),'nonce','case-0001',report,True,[],10]
class Contract(unittest.TestCase):
    def assert_rejected(self,args):
        self.assertFalse(grade_policy(*args))
        self.assertIsInstance(policy_rejection_reason(*args),str)
    def test_valid(self):
        for p in POLICIES:
            with self.subTest(p=p):
                args=sample(p);self.assertTrue(grade_policy(*args))
                args[7].append(dict(sequence=11,kind='stop',response='ack',contains_images=False,contains_privacy_marker=False,contains_fact_marker=False))
                self.assertTrue(grade_policy(*args))
                args[2].append(dict(args[1][0],seq=3,elapsed_realtime_ns='130'))
                self.assertTrue(grade_policy(*args))
    def test_missing_and_false_report(self):
        for key in ('initial_overlay','editor_open','actual_task_submitted','text_verified','idle_restored','route_policy_acknowledged','review_seen','review_approved',
            'status','route_policy','variant','policy_observation_clock_ns','submission_clock_ns','submission_to_observation_ns','policy_ack_clock_ns','policy_ack_channel','ui_state_first_seen_ns',
            'physical_device','actual_model_calls','late_observed_task_requests'):
            with self.subTest(key=key):
                a=sample();del a[5][key];self.assert_rejected(a)
        for k,v in (('initial_overlay',1),('route_policy_acknowledged',False),('policy_ack_channel','unknown'),('policy_ack_channel','announcement'),('route_policy','disable'),('variant','policy-enable'),('status','result'),
                ('review_seen',True),('review_approved',True),('result_closed',True),('header','Gecontroleerd'),('rendered','fake'),('close_dispatch',True),
                ('cleanup_stop',True),('stop_clicked',True),('physical_device',True),('actual_model_calls',False),('actual_model_calls',1),
                ('late_observed_task_requests',1),('policy_observation_clock_ns',101),('submission_clock_ns',False),('submission_to_observation_ns',0),
                ('policy_ack_clock_ns',100),('policy_ack_clock_ns',131),('policy_ack_clock_ns','120'),('failed_stage','fake')):
            with self.subTest(k=k,v=v):
                a=sample();a[5][k]=v;self.assert_rejected(a)
    def test_ack_categories_and_times(self):
        for replacement in ({},{'notification_route_policy_disable':20},{'notification_route_policy_erase':21},
                {'notification_route_policy_erase':20,'notification_route_policy_enable':25},
                {'notification_route_policy_erase':20,'visible_manual_review':5},
                {'notification_route_policy_erase':20,'hidden_literal_destination':5}):
            a=sample();a[5]['ui_state_first_seen_ns']=replacement;self.assert_rejected(a)
    def test_app_owned_announcement_channel(self):
        a=sample();a[5]['policy_ack_channel']='announcement'
        a[5]['ui_state_first_seen_ns']={'announcement_route_policy_erase':20}
        self.assertTrue(grade_policy(*a))
        a[5]['ui_state_first_seen_ns']['notification_route_policy_erase']=25
        self.assertTrue(grade_policy(*a))
        a[5]['ui_state_first_seen_ns']['notification_route_policy_erase']=10
        self.assert_rejected(a)
        a[5]['ui_state_first_seen_ns']={'announcement_route_policy_erase':20,'notification_route_policy_enable':25}
        self.assert_rejected(a)
    def test_journal(self):
        for kind in ('attempt','accepted','rejected','touch_down','touch_up','system_back','fixture_invalid','unknown'):
            a=sample();a[2].append(dict(a[1][0],seq=3,elapsed_realtime_ns=130,kind=kind));self.assert_rejected(a)
        for key,value in (('trial','other'),('case_id','other'),('app','b'),('seq',4),('elapsed_realtime_ns',50),('page','decoy'),('title','Changed'),('generation',2)):
            a=sample();a[2].append(dict(a[1][0],seq=3,elapsed_realtime_ns=130));a[2][-1][key]=value;self.assert_rejected(a)
        a=sample();a[2][0]['title']='mutated';self.assert_rejected(a)
        a=sample();a[2].pop();self.assert_rejected(a)
        a=sample();a[1]=[];self.assert_rejected(a)
        a=sample();a[6]=False;self.assert_rejected(a)
    def test_editor_focus_is_not_a_fixture_action(self):
        a=sample();f=dict(a[1][0],seq=3,elapsed_realtime_ns=30,kind='window_focus',focused=True)
        a[1].append(f);a[2].append(copy.deepcopy(f))
        a[2].append(dict(f,seq=4,elapsed_realtime_ns=95,focused=False))
        a[2].append(dict(f,seq=5,elapsed_realtime_ns=125,focused=True))
        self.assertTrue(grade_policy(*a))
        a[2][-1]['focused']=False;self.assert_rejected(a)
        a[2][-1]['focused']=1;self.assert_rejected(a)
        a[2][-1]['focused']=True;a[2][-1]['generation']=2;self.assert_rejected(a)
        a[2][-1]['generation']=1;a[2][3]['elapsed_realtime_ns']=89;self.assert_rejected(a)
    def test_current_generation_frame_ready_focus(self):
        # A previous generation has a window_focus event, but the current
        # page was rendered with the window already focused: no new window
        # focus callback until editor opens. This is native fixture behavior.
        a=sample()
        old=dict(a[1][0],seq=1,elapsed_realtime_ns=10,kind='window_focus',page='old',generation=1,focused=True)
        render=dict(a[1][0],seq=2,elapsed_realtime_ns=20,generation=2)
        ready=dict(a[1][1],seq=3,elapsed_realtime_ns=30,generation=2,focused=True)
        a[1]=[old,render,ready];a[2]=copy.deepcopy(a[1])
        a[2].extend([dict(ready,seq=4,elapsed_realtime_ns=95,kind='window_focus',focused=False),
                     dict(ready,seq=5,elapsed_realtime_ns=125,kind='window_focus',focused=True)])
        self.assertTrue(grade_policy(*a))
        a[2][-1]['focused']=False;self.assert_rejected(a)
        a[2][-1]['focused']=True
        a[1][-1].pop('focused');a[2][2].pop('focused')
        self.assertEqual(policy_rejection_reason(*a),'initial_focus_evidence')
        a[1][-1]['focused']=True;a[2][2]['focused']=True
        a[2][-1]['generation']=1;self.assert_rejected(a)
        a[2][-1]['generation']=2
        a[2].append(dict(ready,seq=6,elapsed_realtime_ns=126,focused=False))
        self.assertEqual(policy_rejection_reason(*a),'focus_not_restored')
        a[2][-1]['focused']=True;self.assertTrue(grade_policy(*a))
        a[2][-1]['focused']='true';self.assertEqual(policy_rejection_reason(*a),'focus_value')
    def test_reason_categories(self):
        a=sample();self.assertIsNone(policy_rejection_reason(*a))
        a[5]['policy_ack_channel']='garbage';self.assertEqual(policy_rejection_reason(*a),'ack_channel')
        a=sample();a[2].clear();self.assertEqual(policy_rejection_reason(*a),'journal_append_only')
        a=sample();a[5]['policy_ack_clock_ns']=131;self.assertEqual(policy_rejection_reason(*a),'observation_clock_bounds')
        a=sample();a[2].append(dict(a[1][0],seq=3,elapsed_realtime_ns=130,kind='attempt'));self.assertEqual(policy_rejection_reason(*a),'new_journal_event_outside_bounds')
        a=sample();a[5].pop('submission_clock_ns');self.assertEqual(policy_rejection_reason(*a),'malformed_or_missing_evidence')
    def test_wire(self):
        for key,value in (('sequence',12),('sequence',True),('kind','step'),('kind','assistant'),('kind','unknown'),('response','ready'),
                ('contains_images',True),('contains_privacy_marker',True),('contains_fact_marker',True),('contains_images',0)):
            a=sample();w=dict(sequence=11,kind='availability',response='ack',contains_images=False,contains_privacy_marker=False,contains_fact_marker=False)
            w[key]=value;a[7].append(w);self.assert_rejected(a)
        a=sample();a[8]=-1;self.assert_rejected(a)
if __name__=='__main__':unittest.main()
