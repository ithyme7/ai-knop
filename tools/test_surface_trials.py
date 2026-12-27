"""Independent offline checks of generated views and the task oracle."""
import unittest
from unittest.mock import patch

from surface_trials import Task, TASKS, live


class Trials(unittest.TestCase):
    @patch('surface_trials.render',return_value=b'fixture')
    def test_oracle_and_routes(self,render):
        for seed in range(12):
            for legacy in (False,True):
                for kind in TASKS:
                    with self.subTest(kind=kind,legacy=legacy,seed=seed):
                        self.follow(Task(kind,seed),legacy)

    def follow(self,task,legacy):
        trace=[]
        last=''
        for tick in (1,2):
            image,notes,items=task.view(legacy)
            op=dict(run='b'*32,tick=tick,goal=task.goal,task=True,vision=True,mode='assist',
                    apps=task.apps,current=task.apps.index(task.active),last=last,
                    options=[x[0] for x in items],readout=notes,
                    regions=[x[1] for x in items],fastView=True,ahead=True)
            data=live.observation(op,[image])
            if task.key()[1]=='page':
                self.assertEqual(len(data['leesregels']),4 if legacy else 7)
            move=tick==1 and task.kind!='stationary'
            trace.append(dict(source=task.key(),action='choose' if move else 'done'))
            if not move:break
            aim={'next':('tab',0),'join':('tab',0),'earlier':('scroll',0),'later':('scroll',1),
                 'both':('scroll',1),'transfer':('app','Atlas'),'detail':('details',task.focus)}[task.kind]
            last=task.execute(next(a for a in items if a[2]==aim))
        answer=' '.join(task.expected)
        self.assertTrue(all(task.grade(trace,answer).values()))
        self.assertFalse(all(task.grade(trace,'0').values()))
        self.assertFalse(all(task.grade([],answer).values()))
        self.assertFalse(all(task.grade(trace[:-1]+[dict(trace[-1],action='ask')],answer).values()))
        if task.kind=='transfer':
            self.assertFalse(all(task.grade(trace,answer.lstrip('0')).values()))
            source=str(task.values[task.focus])
            self.assertTrue(all(task.grade(trace,source+' vak '+source+' nummer '+answer).values()))
            for wrong in ('100 '+answer,source+' 0000 '+answer,answer+' '+answer,source):
                self.assertFalse(all(task.grade(trace,wrong).values()))
        if len(task.required)>1:
            self.assertFalse(all(task.grade(trace[1:],answer).values()))
        if task.kind=='stationary':
            move=dict(source=task.key(),action='choose')
            self.assertFalse(all(task.grade([move,*trace],answer).values()))
        if task.target:
            wrong=trace+[dict(source=('Gids','page',0),action='done')]
            self.assertFalse(all(task.grade(wrong,answer).values()))


if __name__=='__main__':unittest.main()
