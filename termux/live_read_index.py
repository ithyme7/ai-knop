"""Find prior readings in the active task, without granting them proof.

This is an eviction / presentation index only. It does not keep copies of
readouts, image bytes, choices, user answers, or cross-session state.
"""
from collections import Counter
import re
import unicodedata

_WORDS=re.compile(r'[^\W_]+')

def words(text):
    return frozenset(w for w in _WORDS.findall(unicodedata.normalize('NFC',text.casefold()))
                     if len(w)>1 or w.isdecimal())


class ReadIndex:
    def __init__(self):
        self.goal=None
        self.terms=frozenset()
        self.cited={}
        # Only ordinals in the user query, keyed by immutable task ticks.
        self.hits={}
        self.ordinals={}

    def discard(self,tick):
        self.hits.pop(tick,None)
        for slot in tuple(self.cited):
            if self.cited[slot]==tick:del self.cited[slot]

    def using(self,goal):
        if self.goal!=goal:
            self.goal=goal
            self.terms=words(goal)
            self.ordinals={token:k for k,token in enumerate(self.terms)}
            self.cited.clear()
            self.hits.clear()

    def before_disconnect(self,items,proofs,kept):
        # The old image will be gone. A previous citation is a locator,
        # never a carried-over verdict. A new model must check for itself.
        for slot,(item,tick) in enumerate(zip(items,proofs),1):
            if tick:
                self.cited.pop(slot,None)
                if (item.get('soort')=='lezen' and kept.get(tick,{}).get('alleen_leesregels')
                        and item.get('app') in ('',kept[tick]['app'])):
                    self.cited[slot]=tick
        self.cited={slot:tick for slot,tick in self.cited.items()
                    if kept.get(tick,{}).get('alleen_leesregels')}
        for tick in tuple(self.hits):
            if tick not in kept:del self.hits[tick]

    def priority(self,pages):
        """Favor unusual overlaps with the actual goal over repeated chrome.

        No app or language dictionary. A shared banner on every view has
        zero weight. Distinct numbers keep their exact spelling.
        """
        n=len(pages)
        hits={}
        coverage=Counter()
        labels=Counter()
        for tick,rows in pages.items():
            evidence=self.hits.get(tick)
            if evidence is None:
                overlap=set()
                whole=set()
                for row in rows:
                    terms=words(row[-1])
                    matching=self.terms.intersection(terms)
                    if matching:
                        ids={self.ordinals[w] for w in matching}
                        overlap.update(ids)
                        # A name may occur in both a persistent banner and
                        # a stand-alone result. Count those separately.
                        if len(matching)==len(terms):whole.update(ids)
                evidence=(overlap,whole)
            coverage.update(evidence[0])
            labels.update(evidence[1])
            hits[tick]=evidence
        self.hits=hits
        def weight(counts,ids):
            return sum((n-counts[w])*n//counts[w] for w in ids)
        return {tick:(weight(labels,whole),weight(coverage,overlap))
                for tick,(overlap,whole) in hits.items()}

    def annotate(self,page,items,proofs):
        """Annotate a delivered, text-only page. Use original row indexes.
        Do not supply targets or infer any relation between adjacent values.
        """
        tick=page['beurt']
        prior=[]
        overlaps=[]
        labels=[words(row[-1]) for row in page['regels']]
        for slot,(item,proof) in enumerate(zip(items,proofs),1):
            if proof or item.get('soort')!='lezen' or item.get('app') not in ('',page['app']):
                continue
            if self.cited.get(slot)==tick:prior.append(slot)
            query=words(item['resultaat'])
            rows=[k for k,label in enumerate(labels,1) if label and label<=query]
            # Ubiquitous labels do not localize a specific answer.
            if 0<len(rows)<=4:overlaps.append([slot,rows])
        if prior:page['eerder_aangehaald_bij']=prior
        if overlaps:page['tekstoverlap_met_deeldoel']=overlaps
        named=[k for k,label in enumerate(labels,1) if label and label<=self.terms]
        if 0<len(named)<=8:page['tekstoverlap_met_opdracht']=named
