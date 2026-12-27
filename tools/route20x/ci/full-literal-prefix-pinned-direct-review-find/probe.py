"""Independent alternate phrase study; original grading and lane unchanged."""
import importlib.util,sys
from pathlib import Path
from find_form import find_form
HERE=Path(__file__).resolve().parent
PREFIX=HERE.parent/'full-literal-prefix'
sys.path.insert(0,str(PREFIX))
spec=importlib.util.spec_from_file_location('external_prefix_find_form',PREFIX/'probe.py')
prefix=importlib.util.module_from_spec(spec);spec.loader.exec_module(prefix)
original_observe=prefix.observe
def observe(emu,peer,wire,case):
    # Same text entered via the actual editor on both arms. No bypass of app
    # routing, no synthetic graph or permission changes.
    alternate=dict(case,goal=find_form(case['goal']))
    report,finished=original_observe(emu,peer,wire,alternate)
    report['input_form']='find_and_open'
    return report,finished
prefix.observe=observe
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD BASELINE CANDIDATE OBSERVER PEER')
    prefix.main(prefix.task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
