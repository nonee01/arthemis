"""Draw the flyby as a white technical plate, docs/plate.webp. The camera closes in on the Moon while the link drops.

python export_plate.py [out.webp] [font file]
"""
import logging
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.font_manager as fonts
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from arthemis import main as am

INK, GREY, PALE, RED = '#111111', '#555555', '#c4c4c4', '#d62728'
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
plt.rcParams.update({'font.family': ['Arial', 'DejaVu Sans'], 'mathtext.fontset': 'cm'})
PAPER = {'fc': 'white', 'ec': 'none', 'pad': 3}  # keeps the lines off the text
MX, DAYS, FRAMES = am.MOON_X, am.MISSION_DAYS, 200


def path(s):
    """The path of main.run_simulation, with s from 0 to 1 over the mission."""
    return (MX + am.FLYBY_ALTITUDE) * np.sin(np.pi * s), 120000 * np.sin(2 * np.pi * s)


def lost(s):
    x, y = path(s)
    return bool(am.check_los(x, y, moon_x=MX, moon_y=am.MOON_Y, moon_radius=am.MOON_RADIUS,
                             moon_display_scale=am.MOON_DISPLAY_SCALE))


def ease(u):
    u = np.clip(u, 0, 1)
    return u ** 3 * (6 * u * u - 15 * u + 10)


def main(out):
    s_all = np.linspace(0, 1, 1200)
    X, Y = path(s_all)
    speed = np.hypot(np.gradient(X, s_all), np.gradient(Y, s_all)) / (DAYS * 86400)
    lim = plt.Normalize(speed.min(), speed.max())
    # the mission runs fast on the way out and back, slowly behind the Moon
    clock = np.interp(np.linspace(0, 1, FRAMES), [0, .32, .68, 1], [0, .465, .535, 1])
    clock = np.convolve(np.pad(clock, 8, mode='edge'), np.ones(17) / 17, 'valid')
    fig = plt.figure(figsize=(10, 5.8), dpi=90)
    frames = []
    for k, s in enumerate(clock):
        fig.clf()
        u = k / FRAMES
        z = ease((u - .22) / .12) - ease((u - .70) / .12)
        w = 560000 * (1 - z) + 115000 * z
        cx, cy = (MX * .5 + 5000) * (1 - z) + (MX - 12000) * z, -18000 * (1 - z) - 5000 * z
        ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off'); ax.set_aspect('equal')
        ax.set_xlim(cx - w / 2, cx + w / 2); ax.set_ylim(cy - w * .29, cy + w * .29)
        for g in np.arange(-400000, 900000, 40000):
            ax.plot([g, g], [-4e5, 4e5], color='#ececec', lw=.6, zorder=0)
            ax.plot([-4e5, 9e5], [g, g], color='#ececec', lw=.6, zorder=0)
        ax.plot(X, Y, color=INK, lw=.8, dashes=(12, 4, 2, 4), zorder=1)
        x, y = path(s)
        off = lost(s)
        moon_r = am.MOON_RADIUS * am.MOON_DISPLAY_SCALE
        for c, r, name in (((0, 0), am.EARTH_RADIUS * 2, 'Earth'), ((MX, am.MOON_Y), moon_r, 'Moon')):
            ax.add_patch(plt.Circle(c, r, fc='white', ec=RED if off and name == 'Moon' else INK, lw=1.3, zorder=5))
            ax.text(c[0] - r * .8, c[1] - r * .8 - w * .008, name, ha='right', va='top', fontsize=11, color=INK, zorder=6)
        i = np.searchsorted(s_all, s)
        pts = np.column_stack((X[:i + 1], Y[:i + 1]))
        if i > 1:
            ax.add_collection(LineCollection(np.stack((pts[:-1], pts[1:]), 1), lw=3, zorder=3, capstyle='round',
                                             colors=plt.cm.jet(lim(speed[1:i + 1]))))
        if off:
            d = np.hypot(MX, am.MOON_Y) - moon_r
            ax.plot([0, x * d / np.hypot(x, y)], [0, y * d / np.hypot(x, y)], color=RED, lw=1.2, zorder=4)
        else:
            ax.plot([0, x], [0, y], color=INK, lw=1, zorder=4)
        ax.plot([x], [y], 'o', ms=9, mfc=RED if off else plt.cm.jet(lim(speed[min(i, 1199)])), mec=INK, mew=1.2, zorder=8)
        fig.text(.036, .085, 'A  F R E E  R E T U R N  P A S T  T H E  M O O N', fontsize=15, color=INK, bbox=PAPER)
        fig.text(.036, .045, 'The Moon cuts the radio link.' if off else 'The line to Earth is the radio link.',
                 fontsize=11, color=RED if off else GREY, bbox=PAPER)
        fig.text(.964, .93, f'day {s * DAYS:.2f}', fontsize=11, color=GREY, ha='right')
        fig.text(.964, .893, f'{np.interp(s, s_all, speed):.2f} km/s', fontsize=11, color=GREY, ha='right')
        fig.canvas.draw()
        frames.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()))
    assert any(map(lost, clock)), 'the link never drops, check the geometry'
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=50, loop=0, quality=70, method=3)
    print(out, os.path.getsize(out) // 1024, 'KB')


if __name__ == '__main__':
    if len(sys.argv) > 2:
        fonts.fontManager.addfont(sys.argv[2])
        plt.rcParams['font.family'] = fonts.FontProperties(fname=sys.argv[2]).get_name()
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'docs', 'plate.webp'))
