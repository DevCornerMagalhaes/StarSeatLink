"""Native Windows host for the Star Seat Link WebView."""
import ctypes
from html import escape
from pathlib import Path
import sys

import webview
from engine import Engine
from web_api import Api, ENGINE_ACTIONS, LED_ACTIONS
from web_assets import WEB, page


def message(text, flags):
    return ctypes.windll.user32.MessageBoxW(None, text, 'Star Seat Link', flags | 0x10000)


def main(args):
    if '--licenses' in args:
        if getattr(sys, 'frozen', False):
            text = Path(__file__).with_name('THIRD_PARTY_NOTICES.txt').read_text('utf8')
        else:
            from notices_bundle import generate
            text = generate()
        html = ('<meta charset="utf-8"><style>pre{font:15px/1.5 Consolas;white-space:pre-wrap;'
                'max-width:90ch;margin:2em auto}</style><pre>' + escape(text) + '</pre>')
        webview.create_window('Star Seat Link licenses', html=html)
        webview.start(gui='edgechromium')
        return
    demo = '--demo' in args
    if not demo:
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.CreateMutexW.restype = ctypes.c_void_p
        mutex = kernel.CreateMutexW(None, True, 'Local\\SeatLinkVKB')
        duplicate = ctypes.get_last_error() == 183
        if not mutex or duplicate:
            message('Star Seat Link is already running.' if duplicate else 'Could not lock Star Seat Link.', 0x40)
            return
    from webview.platforms import winforms
    if not winforms.is_chromium:
        message('Star Seat Link needs the free Microsoft Edge WebView2 Runtime.\n\n'
                'Install it from https://go.microsoft.com/fwlink/p/?LinkId=2124703 and open Star Seat Link again.', 0x30)
        return
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('StarSeatLink.VKB')  # Own taskbar icon.
    engine = Engine(demo)
    engine.page = 'leds' if '--leds' in args else 'manual' if '--manual' in args else 'game'
    window = webview.create_window('Star Seat Link', html=page(), js_api=Api(engine), width=1240, height=860,
                                   min_size=(1040, 700), background_color='#080f18')

    def closing():
        engine.halt()
        if not engine.close() and message('Clear failed. Modifiers may still be active. Exit anyway?', 0x34) != 6:
            engine.resume()
            return False
        return True

    window.events.closing += closing
    engine.start()
    try:
        webview.start(gui='edgechromium', icon=str(WEB / 'icon.ico'))
    finally:
        engine.close()
        engine.shutdown()


if __name__ == '__main__':
    main(sys.argv[1:])
