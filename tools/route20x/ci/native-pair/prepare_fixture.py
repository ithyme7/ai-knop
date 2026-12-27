"""Modify only the temporary, synthetic fixture renderer for semantic pairs.
The original corpus schema remains unchanged. Row IDs select finite fault
variants, not user input. This file must never be run against app sources.
"""
from pathlib import Path
import sys
def main(p):
    if p.name!='FixtureActivity.java' or p.parent.name!='pair-fixture-source':
        raise ValueError('refusing non-disposable fixture source')
    s=p.read_text()
    old='            }else v=text(row.label,18);'
    new='''            }else if(row.id.matches("(pair|unlinked|reverse|extra|desc|click|hidden)_(version|count)[0-9]*"))
                v=semanticPair(row);
            else v=text(row.label,18);'''
    assert s.count(old)==1
    s=s.replace(old,new)
    anchor='    // A pre-draw is NOT proof of pixels reaching the display.'
    body='''    // Dedicated, synthetic semantic labels, not guessed adjacent rows.
    private View semanticPair(Row item){
        int colon=item.label.indexOf(':');
        if(colon<1)throw new IllegalArgumentException("fixture label/value row");
        String labelValue=item.label.substring(0,colon).trim(),number=item.label.substring(colon+1).trim();
        LinearLayout row=column();
        row.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        TextView label=text(labelValue,18),value=text(number,18);
        label.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        value.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        label.setId(allocate(page.id+"."+item.id+".label"));
        value.setId(allocate(page.id+"."+item.id+".value"));
        if(!item.id.startsWith("unlinked_"))label.setLabelFor(value.getId());
        if(item.id.startsWith("desc_"))value.setContentDescription("Andere waarde");
        if(item.id.startsWith("click_"))value.setClickable(true);
        if(item.id.startsWith("hidden_"))value.setVisibility(View.GONE);
        if(item.id.startsWith("reverse_")){
            row.addView(value,new LinearLayout.LayoutParams(-1,-2));
            row.addView(label,new LinearLayout.LayoutParams(-1,-2));
        }else{
            row.addView(label,new LinearLayout.LayoutParams(-1,-2));
            row.addView(value,new LinearLayout.LayoutParams(-1,-2));
        }
        if(item.id.startsWith("extra_"))row.addView(text("Proefinformatie",18),new LinearLayout.LayoutParams(-1,-2));
        return row;
    }

'''
    assert s.count(anchor)==1
    p.write_text(s.replace(anchor,body+anchor))
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: prepare_fixture.py TEMPORARY_PAIR_FIXTURE')
    main(Path(sys.argv[1]))
