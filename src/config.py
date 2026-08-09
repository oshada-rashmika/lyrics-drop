"""
Configuration settings and constants for Terminal Lyrics Player.
"""
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
SONGS_DIR = BASE_DIR / "songs"
AUDIO_DIR = BASE_DIR / "audio"

# Typewriter Animation Settings
DEFAULT_TYPING_SPEED = 0.045  # Seconds per character baseline
MIN_TYPING_SPEED = 0.015      # Fastest typing speed allowed (fast lines)
MAX_TYPING_SPEED = 0.080      # Slowest typing speed allowed (slow lines)
TYPING_COMPLETION_RATIO = 0.85 # Finish typing line within 85% of available duration

# UI Aesthetics
THEME_TITLE_COLOR = "cyan bold"
THEME_ACCENT_COLOR = "bright_magenta bold"
THEME_LYRIC_DONE_COLOR = "bold white"
THEME_LYRIC_ACTIVE_COLOR = "bold cyan"
THEME_LYRIC_SUBTLE_COLOR = "dim white"
THEME_PROGRESS_BAR_COLOR = "magenta"
THEME_BOX_BORDER = "cyan"