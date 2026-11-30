"""Purpose: works around a known bug of pyglet (the window library PsychoPy uses) on macOS.
Now and then macOS hands pyglet an event that is not a normal keyboard or mouse event, and pyglet
then stops the whole task with
    AttributeError: ObjCInstance b'__NSSingleObjectArrayI' has no attribute b'type'
(see github.com/pyglet/pyglet/issues/447; it happens at random, e.g. while a key is held down).
This function makes pyglet skip such an event and carry on. It does nothing on Windows or Linux.
It is called once by open_screen, before the window is opened.
"""
import sys


def fix_mac_events():
    if sys.platform != 'darwin':   # only needed on a Mac
        return
    try:
        from pyglet.window.cocoa import CocoaWindow
    except Exception:
        return                     # another pyglet version: leave it as it is

    original = CocoaWindow.dispatch_events
    if getattr(original, 'isFixed', False):
        return                     # already fixed (e.g. a second task in the same session)

    def dispatch_events(self):
        try:
            original(self)
        except AttributeError:
            pass                   # an unusual macOS event: skip it; the next call goes on as normal

    dispatch_events.isFixed = True
    CocoaWindow.dispatch_events = dispatch_events
