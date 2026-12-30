"""Makes a 16-second New Year video: your SVG city + fireworks + greeting.

Keep these files in one folder:
    cracker.py
    happy_new_year_2027_night_city.svg
    DancingScript.woff

Run:  python cracker.py
"""
import io
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright


# ============ 1. SETTINGS (safe to change) ============

FOLDER = Path(__file__).parent
SCENE_FILE = FOLDER / 'happy_new_year_2027_night_city.svg'
FONT_FILE = FOLDER / 'DancingScript.woff'
OUTPUT_FILE = FOLDER / 'new_year_2027.mp4'

WIDTH, HEIGHT = 720, 1280
SECONDS = 16
FPS = 30            # video frames per second
SCENE_FPS = 10      # the city is redrawn less often, to save time

TITLE_START = 9.5   # second when the greeting starts to appear
ROCKET_TIME = 0.9   # seconds a rocket takes to rise
BURST_TIME = 2.4    # seconds a burst stays visible

COLOURS = {
    'gold': (255, 190, 80),   'pink': (255, 70, 150),  'blue': (70, 120, 255),
    'violet': (170, 80, 255), 'red': (255, 50, 40),    'white': (240, 240, 255),
    'orange': (255, 130, 40),
}

# One line per cracker: (burst second, x, y, size, colour)
# x, y and size are fractions: x = 0.5 is the middle, y = 0 is the top.
CRACKERS = [
    (3.9, .22, .20, .22, 'gold'),
    (5.0, .22, .22, .29, 'orange'),
    (5.2, .74, .21, .23, 'pink'),
    (6.0, .18, .33, .20, 'blue'),
    (6.3, .78, .34, .18, 'violet'),
    (6.9, .32, .20, .24, 'red'),
    (7.1, .68, .18, .11, 'gold'),
    (7.3, .76, .35, .19, 'violet'),
    (7.9, .28, .26, .20, 'blue'),
    (8.2, .53, .19, .18, 'white'),
    (8.4, .70, .23, .24, 'orange'),
    (9.0, .24, .29, .21, 'blue'),
    (9.2, .76, .27, .25, 'red'),
    (10.2, .18, .35, .17, 'violet'),
    (10.4, .80, .35, .16, 'blue'),
    (11.0, .56, .19, .33, 'gold'),
    (11.1, .27, .30, .24, 'pink'),
    (11.3, .77, .31, .24, 'blue'),
    (12.2, .21, .36, .14, 'gold'),
    (13.0, .23, .34, .18, 'orange'),
    (13.2, .76, .35, .17, 'gold'),
    (14.0, .25, .33, .18, 'pink'),
    (14.2, .76, .32, .17, 'violet'),
    (15.0, .22, .37, .17, 'orange'),
    (15.1, .78, .36, .17, 'pink'),
]


# ============ 2. FIREWORKS ============

def draw_dot(pen, x, y, radius, colour, brightness):
    if brightness > 0.03:
        shade = tuple(int(c * min(brightness, 1)) for c in colour)
        pen.ellipse([x - radius, y - radius, x + radius, y + radius], fill=shade)


def burst_shape(seed):
    """Dot positions for a round burst: 44 spokes with 6 dots on each."""
    random = np.random.default_rng(seed)
    angles = np.linspace(0, 2 * np.pi, 44, endpoint=False) + random.uniform(0, .1, 44)
    lengths = random.uniform(.9, 1.06, 44)
    directions = np.c_[np.cos(angles), np.sin(angles)]
    return np.vstack([directions * (step * lengths)[:, None]
                      for step in (1, .88, .76, .63, .5, .37)])


def draw_rocket(pen, x, y, age):
    """A rising dot with a fading tail. age goes from -ROCKET_TIME to 0."""
    ground = HEIGHT * 0.66
    for i in range(10):
        progress = max(0, 1 + (age - i * 0.025) / ROCKET_TIME)
        height = ground + (y - ground) * (1 - (1 - progress) ** 2)
        draw_dot(pen, x, height, 2.2 - i * 0.15, COLOURS['gold'], 1 - i / 10)


def draw_burst(pen, x, y, size, colour, age, seed, random):
    """An explosion that spreads, falls a little, twinkles and fades."""
    shape = burst_shape(seed)
    fade = min(1, (BURST_TIME - age) / 1.3)

    for i in range(4):                        # 4 copies make a short trail
        past = age - i * 0.06
        if past < 0:
            break
        spread = (1 - np.exp(-3.4 * past)) * size     # fast, then slower
        fall = 22 * past * past                       # gravity
        dots = shape * spread + (x, y + fall)

        twinkle = np.ones(len(shape))
        if age > 1.2:
            twinkle = random.uniform(.55, 1.15, len(shape))

        dot_colour = (255, 245, 220) if age < .12 else colour   # white flash
        for (dot_x, dot_y), sparkle in zip(dots, twinkle):
            draw_dot(pen, dot_x, dot_y, 2.6 - i * 0.35, dot_colour,
                     fade * sparkle * (1 - i / 5))


def draw_fireworks(time):
    """All rockets and bursts visible at this moment, on a black image."""
    image = Image.new('RGB', (WIDTH, HEIGHT))
    pen = ImageDraw.Draw(image)
    random = np.random.default_rng(int(time * FPS))

    for number, (start, x, y, size, name) in enumerate(CRACKERS):
        age = time - start
        x, y, size = x * WIDTH, y * HEIGHT, size * WIDTH
        if -ROCKET_TIME <= age < 0:
            draw_rocket(pen, x, y, age)
        elif 0 <= age < BURST_TIME:
            draw_burst(pen, x, y, size, COLOURS[name], age, number, random)
    return image


# ============ 3. GLOW AND GREETING ============

def add_glow(image, glows):
    """Adds blurred copies of an image to itself: (blur size, strength)."""
    result = np.asarray(image, np.float32)
    for blur, strength in glows:
        blurred = image.filter(ImageFilter.GaussianBlur(blur))
        result = result + strength * np.asarray(blurred, np.float32)
    return result


def draw_greeting():
    image = Image.new('RGB', (WIDTH, HEIGHT))
    pen = ImageDraw.Draw(image)
    for text, y, size in [('Happy', 105, 124), ('New Year', 225, 124), ('2027', 335, 92)]:
        font = ImageFont.truetype(str(FONT_FILE), size)
        pen.text((WIDTH / 2, y), text, font=font, anchor='mm', fill=(255, 205, 105))
    return add_glow(image, [(6, .8), (20, .9)])


# ============ 4. CITY SCENE ============

def scene_frames():
    """Opens the SVG in a hidden browser and takes pictures of its animation."""
    svg = SCENE_FILE.read_text(encoding='utf-8').split('?>', 1)[-1]
    style = f'body{{margin:0;background:#000}} body>svg{{width:{WIDTH}px;height:{HEIGHT}px}}'
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={'width': WIDTH, 'height': HEIGHT})
        page.set_content(f'<style>{style}</style>{svg}')
        for number in range(SECONDS * SCENE_FPS):
            page.evaluate(
                'ms => document.getAnimations().forEach(a => {a.pause(); a.currentTime = ms})',
                number * 1000 / SCENE_FPS)
            photo = page.screenshot(type='jpeg', quality=92)
            yield np.asarray(Image.open(io.BytesIO(photo)).convert('RGB'), np.float32)
        browser.close()


# ============ 5. PUT IT ALL TOGETHER ============

def make_frame(scene, greeting, time):
    fireworks = add_glow(draw_fireworks(time), [(5, 1.3), (28, 1.6)])
    frame = scene + fireworks

    # reflection in the water (bottom 10% of the screen)
    water = int(HEIGHT * 0.90)
    top = HEIGHT // 5
    frame[water:] += fireworks[top:top + HEIGHT - water][::-1] * 0.3

    # fade in the greeting and darken whatever is behind the letters
    visible = float(np.clip((time - TITLE_START) / 1.2, 0, 1))
    behind = 1 - .55 * visible * np.clip(greeting.max(axis=2, keepdims=True) / 120, 0, 1)
    frame = frame * behind + greeting * visible

    return np.clip(frame, 0, 255).astype(np.uint8)


def main():
    video = subprocess.Popen(
        ['ffmpeg', '-v', 'error', '-y',
         '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WIDTH}x{HEIGHT}',
         '-r', str(FPS), '-i', '-',
         '-c:v', 'libx264', '-crf', '21', '-pix_fmt', 'yuv420p', str(OUTPUT_FILE)],
        stdin=subprocess.PIPE)

    greeting = draw_greeting()
    repeats = FPS // SCENE_FPS
    for number, scene in enumerate(scene_frames()):
        for k in range(repeats):
            time = (number * repeats + k) / FPS
            video.stdin.write(make_frame(scene, greeting, time).tobytes())
        print(f'\rMaking video: {(number + 1) * 100 // (SECONDS * SCENE_FPS)}%', end='')

    video.stdin.close()
    if video.wait() != 0:
        raise SystemExit('\nffmpeg could not make the video')
    print(f'\nDone! Saved as {OUTPUT_FILE.name}')


if __name__ == '__main__':
    main()
