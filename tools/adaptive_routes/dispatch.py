"""One-use trusted dispatch capability; never sent to the model."""
import threading
from learned_routes.observation import Screen


class Permit:
    def __init__(self,source,action,marker,check,cancelled):
        self._source=source;self._action=action;self._marker=marker
        self._check=check;self._cancelled=cancelled;self._used=False;self._closed=False
        self._frame=None;self._owner=threading.get_ident()

    @property
    def frame(self):return self._frame

    @property
    def cancelled(self):
        return (threading.get_ident()!=self._owner or self._closed or self._cancelled.is_set()
                or not self._check())

    def take(self,actual):
        """Consume exactly once on the final trusted scan at physical dispatch."""
        if self._used or threading.get_ident()!=self._owner or self._closed or self._cancelled.is_set():return None
        self._used=True
        source=self._source
        if (type(actual) is not Screen or actual.generation is not source.generation
                or (actual.scope,actual.window,actual.tick)!=(source.scope,source.window,source.tick)
                or not actual.shape or actual.shape!=source.shape or not self._check()):return None
        index,marker=actual.index(self._action),actual.index(self._marker)
        if index is None or marker is None or index==marker:return None
        self._frame=actual
        return index,marker

    def close(self):self._closed=True
