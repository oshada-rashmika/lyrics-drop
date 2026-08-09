# 🎵 Terminal Lyrics Player

A polished, TikTok-style synchronized terminal lyrics player featuring smooth, dynamic typewriter text animations, centered visual presentation, and monotonic high-resolution audio synchronization.

---

## 🌟 Features

- 🎬 **TikTok/Reels Style Presentation**: Centered typewriter lyric animations that update smoothly frame-by-frame.
- ⏱️ **Monotonic High-Res Sync**: Built with `time.perf_counter()` and `pygame.mixer` to ensure tight timing synchronization without clock drift.
- ⚡ **Adaptive Typing Engine**: Dynamically calculates typing speeds per line so fast or short lyric lines finish typing smoothly before transitioning.
- 🎨 **Visual Aesthetics**: Clean, double-buffered, flicker-free presentation powered by [Rich](https://github.com/Textualize/rich).
- 🎮 **Interactive Controls**: Non-blocking keyboard input (`p` to pause/resume, `r` to restart section, `←`/`→` to seek, `q` to quit).
- 📁 **Modular Architecture**: Add new songs easily by placing local audio files in `audio/` and structured JSON timing files in `songs/`.

---

## 📦 Installation & Dependencies

### Prerequisites
- Python 3.8 or higher.

### Step 1: Clone & Navigate
```bash
git clone https://github.com/oshada-rashmika/lyrics-drop.git
cd lyrics-drop
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

> **Dependencies**:
> - `pygame-ce` (or `pygame`): Audio playback engine supporting MP3, WAV, OGG across Windows, macOS, and Linux.
> - `rich`: Terminal UI layout, double-buffered rendering, and styling.

---

## 🚀 Quick Start & Demo

Test out the player immediately using the built-in synthetic audio demo generator:

```bash
# 1. Generate synthetic test audio & demo song config
python -m src.generate_demo

# 2. Run the demo song
python -m src.main demo
```

You can also run the interactive song picker menu:
```bash
python -m src.main
```

---

## 🎶 How to Add Your Own Songs

### Step 1: Add Local Audio File
Place your legally obtained audio file in the `audio/` directory:
```text
audio/song1.mp3
```

### Step 2: Create Lyric Timing File
Create a corresponding JSON file in `songs/song1.json`:

```json
{
  "title": "Pitbull ft. Marc Anthony - Rain Over Me",
  "audio": "../audio/song1.mp3",
  "offset": 60.0,
  "lyrics": [
    {
      "start": 0.5,
      "end": 4.2,
      "text": "Girl, my body don't lie, I'm out of my mind"
    },
    {
      "start": 4.5,
      "end": 7.8,
      "text": "Let it rain over me"
    },
    {
      "start": 8.2,
      "end": 11.9,
      "text": "I'm rising so high, out of my mind"
    },
    {
      "start": 12.2,
      "end": 15.5,
      "text": "So let it rain over me"
    }
  ]
}
```

### Explanation of JSON Timing Fields:
- `title`: The display name of the track.
- `audio`: Path to your local audio file relative to the `songs/` directory.
- `offset`: Timestamp in seconds where the lyric section starts in the original audio file (e.g. `60.0` for 1:00).
- `lyrics`: Array of objects containing:
  - `start`: Section-local start time in seconds (`0.0` represents the `offset` point).
  - `end`: Section-local end time in seconds.
  - `text`: Lyric line string to display.

### Step 3: Play Your Song
Launch directly by song name:
```bash
python -m src.main song1
```

---

## 🎯 Precise Timing & Synchronizing Guide

To synchronize lyrics perfectly with your song:

1. **Set `offset`**: Find the start time of the section in your audio editing software or media player (e.g., 1:00 = `60.0`).
2. **Set `start` and `end`**: Treat the `offset` timestamp as `0.0`. Measure relative timestamps for each line.
3. **Fine-Tune**: While playing, use `[R]` to quickly restart the section and test adjustments until the typewriter animation aligns naturally with the vocal entry.

---

## ⚙️ Adjusting Typing Speed & Animations

Typing speed rules are configured in `src/config.py`:

```python
DEFAULT_TYPING_SPEED = 0.045  # Default seconds per character
MIN_TYPING_SPEED = 0.015      # Maximum speed bound for fast lines
MAX_TYPING_SPEED = 0.080      # Minimum speed bound for slow lines
TYPING_COMPLETION_RATIO = 0.85 # Animation target completion (% of line duration)
```

The engine automatically calculates `char_delay = (line_duration * 0.85) / char_count` and clamps it between `MIN_TYPING_SPEED` and `MAX_TYPING_SPEED` so text always completes smoothly before the line ends.

---

## 🎮 Controls

| Key | Action |
| --- | --- |
| `P` or `Space` | Pause / Resume playback |
| `R` | Restart current lyric section |
| `←` | Seek backward 5 seconds |
| `→` | Seek forward 5 seconds |
| `Q` | Exit player |

---

## 🔊 Supported Audio Formats

- **MP3** (`.mp3`)
- **WAV** (`.wav`)
- **OGG** (`.ogg`)
- **FLAC** (`.flac`)

---

## 📁 Project Structure

```text
terminal-lyrics-player/
│
├── audio/               # Local audio files (e.g. song1.mp3, demo.wav)
│   └── .gitkeep
│
├── songs/               # Lyric timing JSON configurations
│   ├── demo.json
│   └── song1.json
│
├── src/                 # Application source code
│   ├── __init__.py
│   ├── config.py        # Aesthetics, speeds, paths
│   ├── generate_demo.py # Synthetic audio & demo generator
│   ├── keyboard.py      # Non-blocking input listener
│   ├── lyrics.py        # Data parser, validator & typewriter calculations
│   ├── main.py          # Entrypoint CLI & interactive menu
│   ├── player.py        # Pygame audio master & clock sync
│   └── terminal.py      # Rich centered renderer
│
├── requirements.txt     # Dependency specification
├── .gitignore           # Git ignore rules
└── README.md            # Project documentation
```

---

## ⚠️ Legal Note

Users are solely responsible for ensuring they possess legal rights or authorization to use any local audio files and lyrics loaded into this software. Do not distribute copyrighted audio files without permission.
