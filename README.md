# binnenv

A small PyQt5 system-tray app that rotates through Binnenvaart webcam streams in `mpv`. In the tray
dropdown, choose which webcams to play, click **Next webcam** to switch early, or open the current GPS link.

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
- You need `mpv` on your PATH for webcam playback.
- The app saves link selections to `link_selection.json`.
