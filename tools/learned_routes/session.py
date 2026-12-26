"""Task-local coordinator: no terminal proof or automatic writes, ever."""
from functools import wraps
import time
import threading
from .journal import Journal, Executed
from .offer import Offer
from .observation import Screen
from .scope import positive_code

TASK_SECONDS = 120


def serialized(method):
    @wraps(method)
    def run(self, *args, **kwargs):
        with self.store.lock:
            return method(self, *args, **kwargs)
    return run


class Session:
    def __init__(self, store, first, now, enabled=True, clock=time.monotonic):
        self.store = store
        self.epoch = store.lease() if enabled is True else None
        self.first = self.current = first
        self.token = object()
        self.journal = Journal(first, self.token)
        self.stopped = False
        self.cancelled = threading.Event()
        self.closed = False
        self.replanning = False
        self.offer = Offer(())
        self.route = None
        self.alternatives = ()
        self.stage = 0
        self.awaiting = None
        self.now = now
        self.clock = clock
        self.started = clock()
        self.offered = False
        self.decided = False
        self.dispatching = False

    def valid(self):
        return (not self.cancelled.is_set() and not self.stopped and not self.closed and not self.replanning and self.epoch is not None
                and positive_code(self.now) and 0 <= self.clock()-self.started < TASK_SECONDS
                and self.store.lease() == self.epoch)

    def effective_time(self):
        return self.now+int(self.clock()-self.started)

    def stop(self):
        # Publish cancellation even if a trusted actuator is currently in flight.
        self.cancelled.set()
        with self.store.lock:
            self.stopped = True
            self._discard()
            self.journal.abandon()

    @serialized
    def replan(self):
        """Cancel learning and local replay when the trusted planner enters recovery or receives a correction."""
        self.replanning = True
        self._discard()
        self.journal.abandon()

    def _discard(self):
        self.route = None
        self.alternatives = ()
        self.offer = Offer(())
        self.awaiting = None

    @serialized
    def hints(self):
        if self.valid() and not self.offered and not self.decided and not self.dispatching and self.current is self.first and self.awaiting is None:
            self.offered = True
            self.offer = Offer.build(self.store.lookup(self.first.scope, self.first.shape, self.effective_time(), self.epoch))
        return self.offer if self.valid() else Offer(())

    @serialized
    def choose(self, code, action):
        """Called for the planner's first decision, not a local execution."""
        if self.valid() and not self.decided and not self.dispatching and self.current is self.first and self.awaiting is None:
            self.decided = True
            self.alternatives = self.offer.selected_paths(code, action)
            self.route = self.alternatives[0] if self.alternatives else None
        else:
            self._discard()
        self.offer = Offer(())
        self.stage = 0
        return self.route is not None

    @serialized
    def executed(self, receipt):
        """Receipt only after the trusted actuator accepted the current action."""
        if not self.valid() or self.dispatching or type(receipt) is not Executed:
            self._discard()
            self.journal.abandon()
            return False
        expected = None if self.route is None else (self.route.first, self.route.second, self.route.third)[self.stage]
        if self.awaiting is not None or (expected is not None and receipt.action is not expected):
            self._discard()
        if not self.journal.executed(receipt):
            self._discard()
            return False
        self.awaiting = receipt
        return True

    @serialized
    def observed(self, screen):
        old = self.current
        self.current = screen
        receipt = self.awaiting
        self.awaiting = None
        if not self.valid() or self.dispatching or type(screen) is not Screen or receipt is None or not screen.next_to(old):
            self._discard()
            self.journal.abandon()
            return False
        learned = self.journal.observe(screen)
        if not learned or self.route is None:
            self._discard()
            return False
        self.stage += 1
        if self.stage >= 3:
            self._discard()
            return False
        if self.stage == 1:
            matches = tuple(r for r in self.alternatives if r.middle == screen.shape)
            self.alternatives = ()
            if len(matches) != 1:
                self._discard()
                return False
            self.route = matches[0]
        expected = (self.route.middle, self.route.last)[self.stage-1]
        if screen.shape != expected:
            self._discard()
            return False
        return True

    def local(self, fresh, actuator):
        """Issue at most one checked tap; callback must be synchronous and trusted.

        STOP and the store's controls share this lock. The integration must also
        serialize fresh scanning and dispatch against its own STOP/permission gate.
        The callback receives only current-frame indices, never a saved coordinate.
        """
        with self.store.lock:
            if (not self.valid() or self.route is None or self.stage not in (1, 2)
                    or self.awaiting is not None or type(fresh) is not Screen
                    or self.dispatching or not fresh.shape or fresh.shape != self.current.shape
                    or fresh.generation is not self.current.generation
                    or (fresh.scope, fresh.window, fresh.tick) != (self.current.scope, self.current.window, self.current.tick)):
                self._discard()
                return False
            # Expiry or eviction can happen while a planner request is in flight.
            # Never keep a formerly valid route alive past its storage lease.
            if self.route not in self.store.lookup(self.first.scope, self.first.shape,
                                                   self.effective_time(), self.epoch):
                self._discard()
                return False
            action = (self.route.second, self.route.third)[self.stage-1]
            index, marker = fresh.index(action), fresh.index(self.route.marker)
            if index is None or marker is None or index == marker:
                self._discard()
                return False
            # Reserve the one-use opportunity; actual execution is recorded
            # only after the trusted actuator returns an accepted receipt.
            self.dispatching = True
            self.current = self.journal.current = fresh
            route = self.route
            try:
                accepted = not self.cancelled.is_set() and actuator(index, marker) is True
            except Exception:
                accepted = False
            finally:
                self.dispatching = False
            if not accepted or not self.valid() or self.route is not route:
                self._discard()
                self.journal.abandon()
                return False
            if not self.executed(Executed(fresh.tick, action, True, fresh.generation)):
                return False
            return True

    def finish(self, outcome, now):
        with self.store.lock:
            active = (self.valid() and not self.dispatching and positive_code(now)
                      and 0 <= now-self.now < TASK_SECONDS)
            self.closed = True
            self._discard()
            route = self.journal.finish(outcome)
            return bool(active and route and self.store.save(self.first.scope, route, now, self.epoch))
