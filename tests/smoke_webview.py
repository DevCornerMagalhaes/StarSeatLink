"""Exercise the real HTML components in a hidden demo WebView2 on Windows."""
import sys
import tempfile
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'SeatLink'))
import webview
from engine import Engine
from lights import Lights
from web_api import Api
from web_assets import page


def exercise(window, failures):
    def wait(expression):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if window.evaluate_js(expression):
                return
            time.sleep(.08)
        raise AssertionError(expression)

    def click(selector):
        window.evaluate_js(f'document.querySelector("{selector}").dispatchEvent(new MouseEvent("click", {{bubbles: true}}))')

    try:
        wait("document.querySelectorAll('.cell').length === 56 && document.querySelectorAll('.stick').length === 2")
        click('#sample')
        wait("document.querySelector('#mode').textContent === 'Mining'")
        click('[data-page=manual]')
        wait("document.querySelector('#page-manual').classList.contains('on')")
        click('#subs .key')
        wait("document.querySelector('#subs .key.on') !== null")
        click('[data-page=leds]')
        wait("document.querySelectorAll('#board .lamp').length === 12")
        click("[data-lamp='-1']")
        wait("document.querySelector('#join').checked")
        window.evaluate_js("const s=document.querySelector('#source'); s.value='Landing gear'; s.dispatchEvent(new Event('change'))")
        wait("document.querySelectorAll('.rule').length === 4")
        click('.rule .sw')
        click('.rule button')
        wait("document.querySelector('.lamp .lit') !== null")
        click("[data-lamp='18']")
        wait("document.querySelector('#lamp').textContent.includes('Gear center')")
        window.evaluate_js("const d=document.querySelector('#led-stick'); d.value='0200'; d.dispatchEvent(new Event('change'))")
        wait("document.querySelectorAll('#board .lamp').length === 4")
    except Exception:
        failures.append(traceback.format_exc())
    finally:
        window.destroy()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        lights = Lights(lambda *_: None, file=root / 'lighting.json', demo=True)
        engine = Engine(True, lights=lights, config=root / 'modifiers.json')
        engine.tick()
        errors = []
        window = webview.create_window('Demo UI tests', html=page(), js_api=Api(engine), hidden=True)
        window.events.loaded += lambda: exercise(window, errors)
        try:
            webview.start(gui='edgechromium')
        finally:
            engine.shutdown()
        if errors:
            raise SystemExit(errors[0])
        print('WebView2 demo passed')
