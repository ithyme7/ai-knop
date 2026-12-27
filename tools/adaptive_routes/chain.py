"""One model-authorized bounded burst. A new burst always requires a new decision."""
from dataclasses import dataclass
from .offer import Choice


@dataclass(frozen=True)
class Chain:
    paths: tuple
    steps: int
    stage: int=0

    @classmethod
    def arm(cls,choice):
        if type(choice) is not Choice or choice.steps not in (2,3) or not choice.paths:return None
        if any(p.length<choice.steps for p in choice.paths):return None
        return cls(choice.paths,choice.steps)

    @property
    def action(self):
        if not 0<=self.stage<self.steps:return None
        actions={p.actions[self.stage] for p in self.paths}
        return next(iter(actions)) if len(actions)==1 else None

    def advance(self,screen):
        """Return (next chain, status). No action is implied by a result."""
        n=self.stage+1
        if n==self.steps:return None,'exhausted'
        if not screen.shape:return None,'evidence_or_content'
        matches=tuple(p for p in self.paths if p.shapes[n]==screen.shape)
        if len(matches)!=1:return None,'mismatch'
        return Chain(matches,self.steps,n),'armed'

    @property
    def path(self):return self.paths[0] if len(self.paths)==1 else None

    @property
    def marker(self):
        return self.path.markers[self.stage-1] if self.path is not None and 1<=self.stage<self.steps else None
