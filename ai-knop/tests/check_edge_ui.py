"""Source contracts for visual isolation; physical rendering needs a device."""
from pathlib import Path
r=Path(__file__).resolve().parents[1]
read=lambda f:(r/f).read_text()
screen=read('ScreenEdge.java')
for flag in ('TYPE_ACCESSIBILITY_OVERLAY','FLAG_NOT_TOUCHABLE','FLAG_NOT_FOCUSABLE','FLAG_NOT_TOUCH_MODAL'):
    assert flag in screen
assert 'IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS' in screen
assert 'c.root.post(reconcile)' in screen
assert 'postInvalidateDelayed(32)' in screen
assert 'removeViewImmediate(old)' in screen
for f in ('ScreenEdge.java','EdgeArt.java','EdgeBar.java','EdgeMotion.java','GlowInput.java'):
    source=read(f)
    for prohibited in ('ModelLink.', 'dispatchGesture(', 'getRoot(', 'getWindows(', 'takeScreenshot', 'Thread.sleep'):
        assert prohibited not in source,(f,prohibited)
glow=read('GlowInput.java')
assert 'paint.setShader(beam)' in glow and 'finally{paint.setShader(old);canvas.restoreToCount(saved);}' in glow
assert 'super.onDraw(canvas);' in glow and 'layout.draw(canvas)' in glow
assert 'changed.run()' in glow and 'value.toString' not in glow
assert 'new GlowInput(c,c::typingGlow)' in read('Companion.java')
assert 'new GlowInput(home,bar::edit)' in read('TextSheet.java')
controls=read('Controls.java')
assert 'edge.clear();root.setVisibility(View.GONE)' in controls
assert 'edge.clear();\n  if(root!=null)dock.close();' in controls
assert 'FLAG_HARDWARE_ACCELERATED' in controls
assert 'if(w.getType()==AccessibilityWindowInfo.TYPE_ACCESSIBILITY_OVERLAY)continue;' in controls
assert 'boolean small=idle;' in read('KeyboardDock.java')
assert 'Dock.join(writing||mode==PICK_APPS,ime,available,height)' in read('KeyboardDock.java')
assert 'Dock.editorTop(available,ime,nextHeight)' in read('KeyboardDock.java')
assert 'c.header.getLocationOnScreen(headerLocation)' in read('KeyboardDock.java')
assert 'Dock.correction(delta,correction,' in read('KeyboardDock.java')
assert 'takeScreenshotOfWindow(target' in read('LiveImage.java')
print('OK | standalone visual layer, native glyph paint, no model/action/capture calls, bounded frame policy, explicit IME ownership')
