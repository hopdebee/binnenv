# binnenv

A small PyQt5 system-tray app that rotates through Binnenvaart webcam streams in `mpv`. Left-click the
tray icon to choose webcams, switch streams, open the current GPS link, or quit Binnenv.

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
