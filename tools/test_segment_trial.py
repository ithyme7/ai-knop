"""Verify the bench adapter offline. Supply a trusted PR 10 checkout."""
import argparse
import json
from pathlib import Path
import unittest
from segment_trial import adapter
import live_brain as live
from live_progress import receipt, STALE

source=None

BASE=dict(run='4'*32,goal='Lees bij de boekenverzamelingen in Atlas welke rubriek zichtbaar is, Thema of Taal. Geef de naam in één woord.',mode='assist',
          vision=False,instant=True,task=True,ahead=True,current=0,apps=['Atlas'],lookaheadWindow=17)


class Picker(live.PhoneServer):
    code='s1+s2'
    def structured(self,req,images,cancel,schema,effort='low'):
        self.last_request=req
        fields=schema['properties']
        first=req['beurt']==1
        result=dict(action='choose' if first else 'wait',index=1 if first else 0,
                    answer='Controleer de volgende pagina.',bewijs=[0])
        if 'doelen' in fields:
            result.update(doelen=[dict(app='Atlas',resultaat='Lees categorie',soort='lezen')],eindplek='')
        if 'na_openen' in fields:result['na_openen']=self.code if first and 'menusegmenten' in req else ''
        if 'vooruit' in fields:result['vooruit']=[]
        for key in ('x','y','value'):
            if key in fields:result[key]='' if key=='value' else 0
        return json.dumps(result)


class Check(unittest.TestCase):
    def begin(self,code='s1+s2',labels=('Menu','Help'),**changes):
        if source is None:self.skipTest('Supply the alternative planner checkout with --source')
        db,wrap=adapter(source)
        self.addCleanup(db.close)
        model=wrap(Picker)
        model.code=code
        self.brain=live.Brain(model)
        self.addCleanup(self.brain.close)
        self.step(1,labels,**changes)
        return self.brain.server.last_request

    def step(self,tick,labels,prior='',cancel=False,**changes):
        last=receipt('nav',prior,'','Atlas') if prior else ''
        op=dict(BASE,tick=tick,last=last,options=[dict(type='nav',label=x) for x in labels])
        op.update(changes)
        return self.brain.step(op,[],lambda:cancel)

    def test_orders_and_confirmation(self):
        for via in ('Bibliotheek','Overzicht'):
            for order in (1,-1):
                req=self.begin()
                self.assertEqual(req['combinatie'],'s1+s2')
                self.assertNotIn('lookaheadWindow',req)
                self.assertNotIn('run',req)
                self.assertNotIn('scope',req)
                for i,(label,prior) in enumerate(((via,'Menu'),('Collecties',via)),2):
                    labels=(label,'Help')[::order]
                    d=self.step(i,labels,prior)
                    self.assertTrue(d['local'] and d['verified'])
                    self.assertEqual(labels[d['index']-1],label)
                    self.assertEqual(labels[d['markerIndex']-1],'Help')
                self.assertIsNone(self.brain.server.ahead)
                self.assertFalse(self.step(4,('Help',),'Collecties',lookaheadWindow=None,seen=['Taal'])['local'])

    def test_reject(self):
        for labels,change in ((('Bibliotheek','Info'),{}),(('Bibliotheek','Help','Help'),{}),
                              (('Bibliotheek','Help','Menu'),{}),(('Bibliotheek','Help'),{'lookaheadWindow':19}),
                              (('Bibliotheek','Help'),{'seen':['Taal']}),(('Bibliotheek','Help'),{'last':STALE})):
            self.begin()
            d=self.step(2,labels,'Menu',**change)
            self.assertFalse(d['local'])
            self.assertNotEqual(d['action'],'done')

    def test_choices(self):
        self.begin('')
        self.assertFalse(self.step(2,('Bibliotheek','Help'),'Menu')['local'])
        self.begin('s1')
        self.assertFalse(self.step(2,('Overzicht','Help'),'Menu')['local'])
        self.begin('s1kort')
        self.assertTrue(self.step(2,('Bibliotheek','Help'),'Menu')['local'])
        self.assertFalse(self.step(3,('Collecties','Help'),'Bibliotheek')['local'])

    def test_stop(self):
        self.begin()
        self.assertIsNone(self.step(2,('Help','Bibliotheek'),'Menu',cancel=True))
        self.assertIsNone(self.brain.server)


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--source',type=Path,required=True)
    source=args.parse_args().source
    unittest.main(argv=['offline'])
