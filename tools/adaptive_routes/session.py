"""Trusted task coordinator enabling fresh offers at later observed menus."""
from dataclasses import dataclass
import threading
import time
from learned_routes.journal import Executed
from learned_routes.observation import Screen
from learned_routes.scope import positive_code
from learned_routes.session import TASK_SECONDS,serialized
from .journal import Ledger
from .offer import Offer
from .chain import Chain
from .dispatch import Permit


@dataclass(frozen=True,repr=False)
class Ticket:
    tick: int
    generation: object
    offer: Offer


class AdaptiveSession:
    def __init__(self,store,first,now,enabled=True,clock=time.monotonic):
        self.store=store;self.epoch=store.lease() if enabled is True else None
        self.first=self.current=first;self.token=object();self.ledger=Ledger(first,self.token)
        self.now=now;self.clock=clock;self.started=clock()
        self.cancelled=threading.Event();self.closed=False;self.replanning=False
        self.chain=None;self.ticket=None;self.issued_tick=None;self.pending=None;self.dispatching=False
        self.status='idle'

    def active(self):
        return (not self.cancelled.is_set() and not self.closed and not self.replanning
                and not self.ledger.closed and self.epoch is not None and positive_code(self.now)
                and 0<=self.clock()-self.started<TASK_SECONDS)

    def valid(self):
        return self.active() and self.store.lease()==self.epoch

    def current_time(self):return self.now+int(self.clock()-self.started)

    def _drop(self,status):
        self.chain=None;self.ticket=None;self.status=status

    def stop(self):
        self.cancelled.set()
        with self.store.lock:self._disable('stopped')

    def _disable(self,status):
        self._drop(status);self.pending=None;self.ledger.abandon()

    @serialized
    def replan(self):
        self.replanning=True;self._disable('replan')

    @serialized
    def hints(self,target=None):
        # Identity of the Ticket, not just its code or tick, binds the reply.
        if (not self.valid() or self.dispatching or self.chain is not None or self.pending is not None
                or not self.current.shape or self.ledger.sealed):return None
        if self.issued_tick==self.current.tick:return self.ticket
        self.issued_tick=self.current.tick
        offer=Offer.build(self.store.lookup(self.current.scope,self.current.shape,self.current_time(),self.epoch),target)
        self.ticket=Ticket(self.current.tick,self.current.generation,offer)
        return self.ticket

    @serialized
    def choose(self,ticket,code,action):
        # A late reply cannot mutate a newer ticket or a selected burst.
        if self.ticket is None or ticket is not self.ticket:return False
        if (not self.valid() or self.dispatching
                or self.pending is not None or self.chain is not None or ticket.tick!=self.current.tick
                or ticket.generation is not self.current.generation):
            self._drop('stale_decision');return False
        self.ticket=None
        choice=ticket.offer.select(code,action)
        if choice and not all(self.store.contains(self.current.scope,path,self.current_time(),self.epoch) for path in choice.paths):choice=None
        self.chain=Chain.arm(choice)
        self.status='selected' if self.chain else 'declined'
        return self.chain is not None

    @serialized
    def executed(self,receipt):
        if not self.valid() or self.dispatching or self.pending is not None or type(receipt) is not Executed:
            self._disable('invalid_receipt');return False
        self.ticket=None
        if self.chain is not None and receipt.action is not self.chain.action:
            self._disable('unexpected_action');return False
        if not self.ledger.executed(receipt):
            self._disable('invalid_receipt');return False
        self.pending=receipt
        return True

    @serialized
    def observed(self,screen):
        if not self.valid() or self.dispatching or self.pending is None or not self.ledger.observe(screen):
            self._disable('invalid_observation');return False
        self.pending=None;self.ticket=None;self.current=screen
        if self.chain is None:
            self.status='planner';return False
        self.chain,self.status=self.chain.advance(screen)
        return self.chain is not None

    def local(self,fresh,actuator):
        """Simulator convenience wrapper. Production uses dispatch() and re-scans."""
        def accepted(permit):
            indexes=permit.take(fresh)
            return indexes is not None and not permit.cancelled and actuator(*indexes) is True
        return self.dispatch(fresh,accepted)

    def dispatch(self,fresh,actuator):
        """Actuator must consume permit on its final scan under the real STOP gate."""
        with self.store.lock:
            chain=self.chain;s=self.current
            # contains() validates the durable lease under the store lock.
            # Keep cancellation/time checks, but avoid a redundant control read.
            if not self.active() or self.dispatching or self.pending is not None or chain is None or chain.stage==0:
                self._drop('unavailable');return False
            if (type(fresh) is not Screen or fresh.generation is not s.generation
                    or (fresh.scope,fresh.window,fresh.tick)!=(s.scope,s.window,s.tick)
                    or not fresh.shape or fresh.shape!=s.shape):
                # Unsolicited changed frames have no causal receipt. Stop this
                # candidate session rather than offering from a stale menu.
                self._disable('freshness');return False
            path=chain.path
            if (path is None or fresh.shape!=path.shapes[chain.stage]
                    or not self.store.contains(s.scope,path,self.current_time(),self.epoch)):
                self._drop('membership');return False
            action,marker=chain.action,chain.marker
            if action in (a for _,a in self.ledger.rows):
                self._drop('repeated_action');return False
            index,anchor=fresh.index(action),fresh.index(marker)
            if index is None or anchor is None or index==anchor:
                self._drop('missing_anchor');return False
            # The stored action and landmark may still match after the user
            # changes destinations. Another visible control requires a fresh
            # decision. Keep the observation and ledger for the planner and
            # drop the old branch before issuing any permit.
            if len(fresh.controls)!=2:
                self._drop('fork');return False
            def still_valid():
                return (self.active() and self.chain is chain and self.pending is None
                        and self.store.contains(s.scope,path,self.current_time(),self.epoch))
            permit=Permit(fresh,action,marker,still_valid,self.cancelled)
            self.dispatching=True
            try:accepted=not self.cancelled.is_set() and actuator(permit) is True
            except Exception:accepted=False
            finally:self.dispatching=False;permit.close()
            if not accepted or permit.frame is None or not self.valid() or self.chain is not chain:
                self._disable('dispatch_rejected');return False
            self.current=self.ledger.current=permit.frame
            return self.executed(Executed.on(permit.frame,action,True))

    def finish(self,proof,now):
        with self.store.lock:
            active=(self.valid() and not self.dispatching and positive_code(now) and 0<=now-self.now<TASK_SECONDS)
            self.closed=True;self._drop('finished');self.pending=None
            segments=self.ledger.finish(proof)
            return len(segments) if active and segments and self.store.save_batch(self.first.scope,segments,now,self.epoch) else 0
