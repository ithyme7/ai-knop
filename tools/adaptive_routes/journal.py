"""Volatile complete-task witness ledger for adaptive route segments."""
from learned_routes.journal import Executed, Outcome
from learned_routes.observation import Screen
from .derive import derive,MAX_TASK_ACTIONS


class Ledger:
    def __init__(self,first,token):
        self.current=first
        self.token=token
        self.rows=[]
        self.ticks=[]
        self.pending=None
        self.closed=type(first) is not Screen or not first.shape
        self.sealed=False

    def abandon(self):
        self.closed=True
        self.pending=None
        self.rows.clear()
        self.ticks.clear()

    def executed(self,receipt):
        s=self.current
        if (self.closed or self.sealed or self.pending is not None or len(self.rows)>=MAX_TASK_ACTIONS
                or type(receipt) is not Executed or receipt.accepted is not True
                or type(receipt.tick) is not int or receipt.tick!=s.tick
                or receipt.generation is not s.generation or receipt.scope!=s.scope
                or type(receipt.window) is not int or receipt.window!=s.window
                or type(receipt.source) is not int or receipt.source!=s.shape
                or s.index(receipt.action) is None):
            self.abandon();return False
        self.pending=receipt
        return True

    def observe(self,screen):
        old=self.current;event=self.pending;self.pending=None
        if (self.closed or self.sealed or event is None or type(screen) is not Screen
                or not screen.next_to(old) or screen.shape==old.shape
                or screen.shape in (s for s,_ in self.rows)
                or (not screen.shape and screen.evidence is not True)):
            self.abandon();return False
        self.current=screen
        self.rows.append((old.shape,event.action));self.ticks.append(old.tick)
        self.sealed=screen.evidence is True
        return True

    def finish(self,proof):
        segments=()
        if (not self.closed and self.sealed and self.pending is None
                and type(proof) is Outcome and proof.task is self.token
                and type(proof.tick) is int and proof.tick==self.current.tick and proof.success is True
                and type(proof.contributing_ticks) is tuple
                and all(type(t) is int for t in proof.contributing_ticks)
                and proof.contributing_ticks==tuple(self.ticks)):
            segments=derive(tuple(self.rows))
        self.abandon()
        return segments
