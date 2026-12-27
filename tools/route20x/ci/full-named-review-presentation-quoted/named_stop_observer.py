#!/usr/bin/env python3
"""Extend exact named STOP observation only; never approve that card."""
import hashlib,sys
from pathlib import Path
BEFORE='a8fa05a16b8d6d33ca23c82fb9dc0b9590bcf4debf0aafdde3dfbb97e39153d7'
AFTER='adb01680d4a61a13562b941e0ac8ea1f47a4e801ada962cec043888c04a7db32'
EDITS=[('                stage="review_stop";require(closed(stopLabel),stage);\n                long await=SystemClock.elapsedRealtime()+5000;\n                while(SystemClock.elapsedRealtime()<await){\n                    if(reviewButton(stopLabel)!=null){report.put("closed_review_seen",true);break;}\n                    SystemClock.sleep(120);\n                }', '                stage="review_stop";\n                boolean exactNamedStop=!closed(stopLabel)&&wanted.equals(stopLabel);\n                require(closed(stopLabel)||exactNamedStop,stage);\n                long await=SystemClock.elapsedRealtime()+5000;boolean witnessed=false;\n                while(SystemClock.elapsedRealtime()<await){\n                    if(reviewButton(stopLabel)!=null){\n                        witnessed=true;\n                        if(exactNamedStop){\n                            long noticed=SystemClock.elapsedRealtimeNanos();\n                            report.put("review_seen",true).put("review_observed_clock_ns",noticed);\n                            report.put("target_reviews",new JSONArray().put(new JSONObject().put("label",wanted)\n                                .put("observed_clock_ns",noticed).put("approved",false)));\n                        }else report.put("closed_review_seen",true);\n                        break;\n                    }\n                    SystemClock.sleep(120);\n                }\n                if(exactNamedStop)require(witnessed,stage);'), ('                report.put("stop_clicked",true).put("stop_after_submission_ns",stopping-submitted);', '                report.put("stop_clicked",true).put("stop_clock_ns",stopping).put("stop_after_submission_ns",stopping-submitted);')]
def patch(p):
    if p.is_symlink() or p.parent.name!='admitted-observer-source' or p.name!='StudyObserver.java':raise ValueError('not disposable observer source')
    b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==BEFORE
    s=b.decode('utf-8')
    for old,new in EDITS:
        assert s.count(old)==1
        s=s.replace(old,new)
    data=s.encode('utf-8');assert hashlib.sha256(data).hexdigest()==AFTER
    p.write_bytes(data);print('exact named STOP observation only: '+BEFORE+' -> '+AFTER)
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: named_stop_observer.py DISPOSABLE_OBSERVER')
    patch(Path(sys.argv[1]))
