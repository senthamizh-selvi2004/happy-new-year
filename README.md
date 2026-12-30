# 🎆 Happy New Year 2027 Video Maker
 
A Python script that turns an animated SVG night city into a 16-second vertical video (720×1280, 30 FPS) with fireworks and a glowing greeting.
 
## Features
 
- Rising rockets and colourful bursts with trails, gravity and twinkle
- Glow effects and water reflections
- Gold “Happy New Year 2027” title that fades in
- Easy to edit: change timing, position, size and colour of each cracker
 
## Project files
 
| File | Purpose |
|---|---|
| `cracker.py` | Main script |
| `happy_new_year_2027_night_city.svg` | Animated city scene |
| `DancingScript.woff` | Title font |
 
## Requirements
 
- Python 3.9 or newer
- [FFmpeg](https://ffmpeg.org/download.html)
 
## Installation
 
Download or clone this repository, open a terminal in its folder, then run:
 
```bash
pip install numpy pillow playwright
python -m playwright install chromium
```
 
Install FFmpeg:
 
```bash
winget install ffmpeg      # Windows
brew install ffmpeg        # macOS
sudo apt install ffmpeg    # Ubuntu / Debian
```
 
## Usage
 
```bash
python cracker.py
```
 
The video is saved as `new_year_2027.mp4` in the same folder. Rendering can take several minutes. The video has no sound.
 
## Customisation
 
Edit the settings at the top of `cracker.py`:
 
- `CRACKERS`: one line per firework `(second, x, y, size, colour)`
- `TITLE_START`: when the greeting appears
- `SECONDS`: video length (add more crackers if you make it longer)
 
## Credits
 
Title font: [Dancing Script](https://github.com/googlefonts/DancingScript), licensed under the SIL Open Font License 1.1.
 
