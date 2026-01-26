# binnenv

A small PyQt5 system-tray app that rotates through Binnenvaart webcam streams and their GPS/ship tracker pages.
It uses `mpv` to play the webcam streams and opens the GPS page in a Chromium app window. You can toggle
which links are eligible from the tray menu.

## Run with uvx

From the project root:

```bash
uvx --from . python loopbinnenv.py
```

Or via the console script:

```bash
uvx --from . binnenv
```

Notes:
- You need `mpv`, `chromium`, and `node` available on your PATH for the media playback and GPS windows.
- The app saves link selections to `link_selection.json`.
