"""Assemble components without a build server or external scripts."""
from pathlib import Path

WEB = Path(__file__).with_name('web')
SCREENS = ('game', 'manual', 'leds')


def page():
    def read(name):
        return (WEB / name).read_text('utf8')

    html = read('index.html')
    styles = [read('style.css')]
    scripts = ["'use strict';", "const $ = s => document.querySelector(s);",
               read('controls.js'), read('leds/board.js')]
    for screen in SCREENS:
        html = html.replace(f'<!-- {screen} -->', read(f'{screen}/view.html'))
        styles.append(read(f'{screen}/style.css'))
        scripts.append(read(f'{screen}/component.js'))
    styles.append(read('shell.css'))
    scripts.append(read('app.js'))
    return html.replace('/*STYLE*/', '\n'.join(styles)).replace('/*SCRIPT*/', '\n'.join(scripts))
