"""Scoring checks, entirely offline."""
from benchmark_horizon import generate,score,LABELS

def test_scores():
    for seed in range(727,732):
        simple,key=generate(seed,100,'fixed')
        rows,alternatives=generate(seed,100,'choose')
        assert key==alternatives==[x[1] for x in simple['schermen']]
        for chosen,(i,times) in zip(key,rows['schermen']):
            assert times[chosen]==min(times.values()) and len(set(times.values()))==3
        task,path=generate(seed,100,'path')
        current='Atlas'
        for expected,(i,menu) in zip(path,task['schermen']):
            assert sorted(menu)==sorted(LABELS) and sorted(menu.values())==sorted(LABELS)
            current=menu[current]
            assert current==expected
        assert score(path,path)['exact']
        assert not score(path,path+['Atlas'])['exact']
        assert not score(path,path[:-1])['exact']
        assert not score(path,None)['exact']
        for i,correct in enumerate(path):
            changed=path.copy()
            changed[i]=next(x for x in LABELS if x!=correct)
            result=score(path,changed)
            assert result['prefix']==i and result['correct']==99 and not result['exact']

if __name__=='__main__':
    test_scores()
    print('OK known maps, independent options, absent and truncated plans, 500 first deviations')
