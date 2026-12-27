"""Independent, read-only outcome verification. No planner, I/O or persistence.

The caller supplies criteria derived from the ORIGINAL task and an authenticated
observation stream. A model's plan, proposed action, citation or answer is never
an observation. See tools/OUTCOME-VERIFIER.md for the deliberate wire limitations.
"""
from collections import defaultdict
from decimal import Decimal, InvalidOperation
import re
import unicodedata

CONFIRMED = "bevestigd"
REFUTED = "weerlegd"
UNKNOWN = "onbekend"
TRUSTED = ("android", "structured")
SCREENS = ("screen",)
LIFECYCLE = ("stop", "pause", "disconnect", "resume", "permission_revoked", "permission_granted")


def _word(value):
    return isinstance(value, str) and bool(value.strip())


def _provider(value):
    if not _word(value):
        return None
    return unicodedata.normalize("NFC", " ".join(value.split())).casefold()


def _price(value):
    # No floats, locale guesses, currency conversion or non-finite arithmetic.
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,14}(?:\.[0-9]{1,6})?", value):
        return None
    try:
        return Decimal(value)
    except InvalidOperation:
        return None


def _result(verdict, reason, evidence=()):
    # No criteria text, page text, app names, provider IDs or prices in output.
    refs = sorted({(e["step"], e["source"]) for e in evidence})
    return {"oordeel": verdict, "reden": reason,
            "bewijs": [{"stap": step, "herkomst": source} for step, source in refs]}


def adapt_android_observation(run_id, request):
    """Adapt an already validated live_brain.observation() result.

    Only foreground is sufficiently specific for an independent app-open check.
    The existing seen labels, content hints, browser query state and receipts
    cannot establish provider/price pairs, page identity or exact field contents.
    The caller must pass the real Android run ID, not a model-supplied ID.
    """
    apps = request.get("gekozen_apps", ())
    app = request.get("actief")
    if (request.get("modus") != "Bedienen" or not _word(run_id)
            or not isinstance(apps, list) or not all(_word(a) for a in apps)
            or len({_provider(a) for a in apps}) != len(apps) or app not in apps
            or type(request.get("beurt")) is not int or request["beurt"] < 1):
        return None
    stale = str(request.get("vorige_stap", "")).startswith(
        "Het scherm veranderde voordat ik de stap kon uitvoeren.")
    event = {"task_id": run_id, "step": request["beurt"], "source": "android",
             "kind": "screen", "app": app, "fresh": not stale,
             "foreground": not stale, "view": "unknown",
             "loading": bool(request.get("bezig_met_laden"))}
    if stale and event["step"] > 1:
        event["invalidates"] = event["step"] - 1
    return event


def adapt_direct_app_receipt(run_id, selected_apps, trace):
    """Adapt a fresh, task-bound direct-open numeric receipt, without file I/O.

    The trace has only anonymous app slots, NO run ID or app names. The trusted
    live caller must bind it to this run and the single selected app. Never use
    a stored anonymous trace as proof for a new task. A standalone direct
    receipt is observation 1 (not an invented Android decision tick).
    """
    if (not _word(run_id) or not isinstance(selected_apps, (list, tuple))
            or len(selected_apps) != 1 or not _word(selected_apps[0])
            or not isinstance(trace, dict)):
        return None
    if (trace.get("kind") != 4 or trace.get("status") != 1 or trace.get("source") != 3
            or trace.get("known") != 1 or trace.get("gaps") != 0
            or type(trace.get("steps")) is not int or trace["steps"] < 1):
        return None
    rows = trace.get("rows")
    if (not isinstance(rows, list) or len(rows) < 2
            or any(not isinstance(r, list) or len(r) < 3 or
                   any(type(v) is not int for v in r[:3]) or r[0] < 0 or r[1] != 0
                   for r in rows)):
        return None
    if any(a[0] > b[0] for a, b in zip(rows, rows[1:])):
        return None
    # Match the existing trace.outcome narrow ACTIVE -> PROVEN receipt.
    if [r[2] for r in rows if len(r) == 3][-2:] != [36, 39]:
        return None
    return {"task_id": run_id, "step": 1, "source": "android",
            "kind": "screen", "app": selected_apps[0], "fresh": True,
            "foreground": True, "view": "unknown", "loading": False}


def _event_stream(task_id, observations):
    """Group trusted observations before replay, never trust conflicting retries."""
    steps = {}
    collisions = set()
    for event in observations:
        if (not isinstance(event, dict) or event.get("task_id") != task_id
                or event.get("source") not in TRUSTED
                or type(event.get("step")) is not int or event["step"] < 1):
            continue
        kind = event.get("kind")
        if kind not in SCREENS + LIFECYCLE:
            continue
        if kind in LIFECYCLE and event["source"] != "android":
            continue
        n = event["step"]
        if n in steps and steps[n] != event:
            collisions.add(n)
        steps.setdefault(n, event)
    return steps, collisions


def _replay(task_id, observations, allowed_apps):
    steps, collisions = _event_stream(task_id, observations)
    history = {}
    current = None
    state = "active"
    gap = False
    barrier = None
    outside_scope = False
    expected = 1
    for n, event in sorted(steps.items()):
        if n != expected or n in collisions:
            gap = True
            current = None
            barrier = event
        expected = n + 1
        if n in collisions:
            continue
        kind = event["kind"]
        if kind == "permission_revoked":
            state, current = ("stopped" if state == "stopped" else "revoked"), None
            barrier = event
            history.clear()
            continue
        if state == "stopped":
            continue
        if kind == "stop":
            state, current = "stopped", None
            barrier = event
            continue
        if kind == "permission_granted":
            if state == "revoked":
                state = "active"
                barrier = None if not gap else barrier
            continue
        if kind in ("disconnect", "pause"):
            if state == "active":
                state, current = ("disconnected" if kind == "disconnect" else "paused"), None
                barrier = event
            continue
        if kind == "resume":
            if state in ("disconnected", "paused"):
                state = "active"
                barrier = None if not gap else barrier
            continue
        if state != "active" or gap:
            continue
        invalid = event.get("invalidates")
        if type(invalid) is int and invalid == n - 1 and invalid > 0:
            history.pop(invalid, None)
        # A fresh packet is not automatically a fresh result. A new screen
        # clears current-state evidence even when its contents aren't known.
        current = None
        if event.get("app") not in allowed_apps:
            outside_scope, barrier = True, event
            continue
        if event.get("fresh") is not True:
            continue
        outside_scope = False
        current = event
        history[n] = event
    return history, current, state, gap or outside_scope, barrier


def _usable(event):
    return (event.get("fresh") is True and event.get("loading") is False
            and event.get("view") not in ("field", "suggestions", "empty", "loading", "unknown"))


def _money(row, criterion):
    if not isinstance(row, dict):
        return None
    if row.get("currency") != criterion["currency"] or row.get("unit") != criterion["unit"]:
        return None
    return _price(row.get("price"))


def _offers(criterion, history, presented):
    count = criterion.get("count")
    ceiling = _price(criterion.get("max_price"))
    if (type(count) is not int or count < 1 or ceiling is None
            or not _word(criterion.get("currency")) or not _word(criterion.get("unit"))
            or criterion.get("sort", "ascending") not in ("ascending", "none")
            or type(criterion.get("inclusive", False)) is not bool):
        return _result(UNKNOWN, "ongeldige prijscriteria")
    if presented is None:
        return _result(UNKNOWN, "geen te controleren antwoord")
    if not isinstance(presented, list) or len(presented) != count:
        return _result(REFUTED, "antwoord heeft onjuist aantal")
    keys = [_provider(row.get("provider")) if isinstance(row, dict) else None for row in presented]
    if None in keys:
        return _result(UNKNOWN, "ontbrekende aanbieder")
    if len(set(keys)) != count:
        return _result(REFUTED, "antwoord telt aanbieders dubbel")
    prices = [_money(row, criterion) for row in presented]
    if any(p is None for p in prices):
        return _result(UNKNOWN, "antwoord mist eenduidige prijs of eenheid")
    if any(p > ceiling or p == ceiling and not criterion.get("inclusive", False) for p in prices):
        return _result(REFUTED, "antwoord overschrijdt prijsgrens")
    if criterion.get("sort", "ascending") == "ascending" and prices != sorted(prices):
        return _result(REFUTED, "antwoord staat niet op prijsvolgorde")

    # Stable source/page identity is required, not the current tab index.
    # Scroll overlap updates a provider in that source, never counts twice.
    # A full replacement snapshot can withdraw old rows; partial scroll cannot.
    pages = defaultdict(dict)
    for event in history.values():
        if (not _usable(event) or event.get("view") != "results"
                or criterion.get("app") not in (None, event["app"])
                or not _word(event.get("page_key")) or not isinstance(event.get("offers"), list)):
            continue
        page = pages[event["app"], event["page_key"]]
        if event.get("complete_snapshot") is True:
            page.clear()
        within = defaultdict(set)
        for row in event["offers"]:
            if not isinstance(row, dict):
                continue
            key = _provider(row.get("provider"))
            if key:
                within[key].add(_money(row, criterion))
        for key, values in within.items():
            page[key] = (next(iter(values)) if len(values) == 1 else None, event)

    evidence = []
    missing = False
    for key, claimed in zip(keys, prices):
        matches = [page[key] for page in pages.values() if key in page]
        if not matches:
            missing = True
            continue
        evidence.extend(event for _, event in matches)
        values = {price for price, _ in matches}
        if len(values) != 1 or None in values:
            missing = True
            continue
        if claimed not in values:
            return _result(REFUTED, "waargenomen prijs weerspreekt antwoord", evidence)
    if missing:
        return _result(UNKNOWN, "prijsbewijs ontbreekt of spreekt elkaar tegen", evidence)
    return _result(CONFIRMED, "unieke aanbieders en prijsvolgorde gecontroleerd", evidence)


def _app(criterion, current):
    if not _word(criterion.get("app")):
        return _result(UNKNOWN, "appcriterium ontbreekt")
    # Only an Android foreground observation can establish the active app.
    if not current or current.get("source") != "android" or current.get("foreground") is not True:
        return _result(UNKNOWN, "actieve app niet gecontroleerd")
    return _result(CONFIRMED if current["app"] == criterion["app"] else REFUTED,
                   "actieve app komt overeen" if current["app"] == criterion["app"]
                   else "andere app actief", [current])


def _destination(criterion, current):
    if (not _word(criterion.get("app")) or not _word(criterion.get("destination"))
            or not current or not _usable(current)):
        return _result(UNKNOWN, "bestemming niet gecontroleerd")
    if current["app"] != criterion["app"]:
        return _result(REFUTED, "andere app actief", [current])
    if current.get("view") != "destination" or not _word(current.get("destination")):
        return _result(UNKNOWN, "geen eenduidige bestemming")
    equal = criterion["destination"] == current["destination"]
    return _result(CONFIRMED if equal else REFUTED,
                   "bestemming komt overeen" if equal else "andere bestemming", [current])


def _text(criterion, history):
    if (not _word(criterion.get("app")) or not _word(criterion.get("field"))
            or not isinstance(criterion.get("text"), str)):
        return _result(UNKNOWN, "tekstcriterium ontbreekt")
    # Latest observation of this exact field supersedes earlier readbacks.
    # A different field, hint, truncated string or model-supplied text isn't proof.
    for event in reversed(list(history.values())):
        if event["app"] != criterion["app"]:
            continue
        rows = event.get("readbacks")
        if not isinstance(rows, list):
            continue
        rows = [r for r in rows if isinstance(r, dict) and r.get("field") == criterion["field"]]
        if not rows:
            continue
        if (len(rows) != 1 or event.get("loading") is not False or event.get("view") != "field"
                or rows[0].get("verified") is not True
                or rows[0].get("complete") is not True or not isinstance(rows[0].get("text"), str)):
            return _result(UNKNOWN, "teruggelezen veld onvolledig", [event])
        equal = rows[0]["text"] == criterion["text"]
        return _result(CONFIRMED if equal else REFUTED,
                       "exacte tekst teruggelezen" if equal else "teruggelezen tekst wijkt af", [event])
    return _result(UNKNOWN, "geen teruglezing van het gevraagde veld")


def verify(criteria, observations, *, task_id, allowed_apps, presented=None,
           end_app=None, ordered=False):
    """Return judgments in criterion order, and a separate whole-task judgment.

    presented maps a zero-based criterion index to the *actual answer's* rows.
    A candidate answer is compared with independently observed rows, never used
    as evidence. All other planner/model information is ignored.
    """
    if (not _word(task_id) or not isinstance(allowed_apps, (list, tuple))
            or not allowed_apps or not all(_word(a) for a in allowed_apps)
            or len({_provider(a) for a in allowed_apps}) != len(allowed_apps)):
        raise ValueError("invalid task scope")
    history, current, state, gap, barrier = _replay(task_id, observations, allowed_apps)
    if not isinstance(presented, dict):
        presented = {}
    results = []
    for i, criterion in enumerate(criteria):
        if not isinstance(criterion, dict):
            result = _result(UNKNOWN, "ongeldig criterium")
        elif criterion.get("app") is not None and criterion["app"] not in allowed_apps:
            result = _result(UNKNOWN, "criterium buiten gekozen apps")
        elif criterion.get("kind") == "offers":
            result = _offers(criterion, history, presented.get(i))
        elif criterion.get("kind") == "app_start":
            result = _app(criterion, current)
        elif criterion.get("kind") == "destination":
            result = _destination(criterion, current)
        elif criterion.get("kind") == "exact_text":
            result = _text(criterion, history)
        else:
            result = _result(UNKNOWN, "criterium niet ondersteund")
        results.append(result)
    verdicts = [r["oordeel"] for r in results]
    end = (_app({"app": end_app}, current) if end_app in allowed_apps
           else _result(UNKNOWN, "eindapp buiten gekozen apps")) if end_app is not None else None
    if state != "active" or gap:
        whole = _result(UNKNOWN, "taak onderbroken of waarnemingen ontbreken",
                        [barrier] if barrier is not None else [])
    elif REFUTED in verdicts or end and end["oordeel"] == REFUTED:
        whole = _result(REFUTED, "een eis is weerlegd")
    elif not verdicts or UNKNOWN in verdicts or end and end["oordeel"] != CONFIRMED:
        whole = _result(UNKNOWN, "een eis mist bewijs")
    else:
        latest = [max((ref["stap"] for ref in r["bewijs"]), default=0) for r in results]
        if ordered and (any(n == 0 for n in latest) or any(a >= b for a, b in zip(latest, latest[1:]))):
            # Observations are not action receipts: a later re-read may have
            # followed a correctly executed earlier action. Never claim that
            # the execution order was wrong on this basis alone.
            whole = _result(UNKNOWN, "vereiste volgorde niet aangetoond")
        else:
            whole = _result(CONFIRMED, "alle eisen bevestigd")
    # The whole-task verdict references the union, even if some individual
    # criteria are unresolved. No model answer or observed value leaves here.
    refs = {(r["stap"], r["herkomst"]) for result in results + ([end] if end else []) + [whole]
            for r in result["bewijs"]}
    whole["bewijs"] = [{"stap": s, "herkomst": p} for s, p in sorted(refs)]
    return {"deeldoelen": results, "taak": whole}
