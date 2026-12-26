"""Generate a small static list of shortcuts. Never read installed app names."""
from pathlib import Path
import sys,json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'.local/share/ai'))
from phone import ALIASES,PINNED
rows=['package nl.lokaal.aiknop;', 'import java.util.*;',
      '// Generated from the built-in Termux aliases by make_aliases.py.',
      'final class Aliases {','    static final Map<String,String> packages=new HashMap<>();',
      '    static final Set<String> pinned=new HashSet<>();','    static {']
for k,(package,_) in sorted(ALIASES.items()):
    rows.append('        packages.put('+json.dumps(k)+','+json.dumps(package)+');')
for k in sorted(PINNED):rows.append('        pinned.add('+json.dumps(k)+');')
rows+=['    }','}','']
(here/'Aliases.java').write_text('\n'.join(rows))
