"""Synthetic hot-path and protocol regressions; no device or model."""
import sys, json, os, tempfile, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/ ".local/share/ai"))
import live_route as route, live_brain as live, model_link as link

assert route.norm('  Open MENU   ') == 'open menu'
assert route.norm('‘Video’s’') == "video's"
assert route.norm('“Één”') == '“één”'

assert set(route.LABELS.values()) == route.CANON
assert "Video's" in route.CANON and "video's" not in route.CANON
