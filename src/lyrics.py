"""
Lyrics models, timing parser, and adaptive typewriter speed engine.
"""
from dataclasses import dataclass
import json
from pathlib import Path
from typing import List, Optional, Tuple

from src.config import (
    DEFAULT_TYPING_SPEED,
    MIN_TYPING_SPEED,
    MAX_TYPING_SPEED,
    TYPING_COMPLETION_RATIO,
    BASE_DIR,
)


@dataclass
class LyricLine:
    """Represents a single line of lyric with timing bounds."""
    start: float
    end: float
    text: str

    @property
    def duration(self) -> float:
        """Returns the duration of the line in seconds."""
        return max(0.01, self.end - self.start)


@dataclass
class SongData:
    """Represents song metadata and synchronized lyrics."""
    title: str
    audio_path: Path
    offset: float
    lyrics: List[LyricLine]
    filepath: Path

    @property
    def total_duration(self) -> float:
        """Returns the total duration based on the last lyric end timestamp."""
        if not self.lyrics:
            return 0.0
        return max(line.end for line in self.lyrics)


class LyricsValidationError(Exception):
    """Custom exception raised when lyric JSON or timestamps are invalid."""
    pass


def load_song(json_path: Path) -> SongData:
    """
    Loads and validates a song JSON file.
    
    Args:
        json_path: Path or string to the song's JSON file.

    Returns:
        SongData object containing metadata and structured lyric timings.

    Raises:
        LyricsValidationError: If JSON structure or timestamps are invalid.
        FileNotFoundError: If the JSON file does not exist.
    """
    json_path = Path(json_path)
    if not json_path.exists():
        raise FileNotFoundError(f"Song file not found: {json_path}")

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise LyricsValidationError(f"Invalid JSON syntax in {json_path.name}: {e}")

    # Required top-level keys
    for key in ("title", "audio", "offset", "lyrics"):
        if key not in data:
            raise LyricsValidationError(f"Missing required key '{key}' in {json_path.name}")

    title = str(data["title"]).strip()
    offset = float(data["offset"])
    audio_str = str(data["audio"]).strip()

    # Resolve audio path relative to BASE_DIR or JSON directory
    raw_audio_path = Path(audio_str)
    if raw_audio_path.is_absolute():
        resolved_audio = raw_audio_path
    else:
        path_from_base = (BASE_DIR / audio_str).resolve()
        path_from_json = (json_path.parent / audio_str).resolve()
        if path_from_base.exists():
            resolved_audio = path_from_base
        elif path_from_json.exists():
            resolved_audio = path_from_json
        else:
            resolved_audio = path_from_base

    raw_lyrics = data["lyrics"]
    if not isinstance(raw_lyrics, list) or len(raw_lyrics) == 0:
        raise LyricsValidationError(f"Field 'lyrics' in {json_path.name} must be a non-empty list.")

    parsed_lines: List[LyricLine] = []
    prev_end = -1.0

    for idx, item in enumerate(raw_lyrics):
        if not isinstance(item, dict):
            raise LyricsValidationError(f"Lyric item index {idx} in {json_path.name} is not an object.")

        for field in ("start", "end", "text"):
            if field not in item:
                raise LyricsValidationError(
                    f"Lyric line #{idx + 1} missing required field '{field}'"
                )

        try:
            start = float(item["start"])
            end = float(item["end"])
            text = str(item["text"])
        except (ValueError, TypeError) as e:
            raise LyricsValidationError(f"Lyric line #{idx + 1} has invalid numbers: {e}")

        if start < 0 or end < 0:
            raise LyricsValidationError(f"Lyric line #{idx + 1} timestamps cannot be negative.")

        if end <= start:
            raise LyricsValidationError(
                f"Lyric line #{idx + 1} ('{text}') end time ({end}s) must be greater than start time ({start}s)."
            )

        if start < prev_end - 0.001:
            raise LyricsValidationError(
                f"Lyric line #{idx + 1} ('{text}') starts before previous line ends ({prev_end:.3f}s)."
            )
        prev_end = end
        parsed_lines.append(LyricLine(start=start, end=end, text=text))

    return SongData(
        title=title,
        audio_path=resolved_audio,
        offset=offset,
        lyrics=parsed_lines,
        filepath=json_path,
    )


def calculate_char_delay(
    line: LyricLine,
    default_speed: float = DEFAULT_TYPING_SPEED,
    min_speed: float = MIN_TYPING_SPEED,
    max_speed: float = MAX_TYPING_SPEED,
) -> float:
    """
    Intelligently calculates the per-character delay so the typewriter animation
    completes smoothly within the line's available duration.
    """
    chars = len(line.text)
    if chars <= 0:
        return default_speed

    # Allocate a fraction of total line duration for typing completion
    available_typing_time = line.duration * TYPING_COMPLETION_RATIO
    target_delay = available_typing_time / chars

    # Clamp target delay within user-defined bounds
    return max(min_speed, min(max_speed, target_delay))


def get_current_line_and_progress(
    lyrics: List[LyricLine],
    elapsed_time: float,
) -> Tuple[Optional[LyricLine], int, int]:
    """
    Determines current active line and its index in the song.

    Returns:
        (active_line, active_index, total_lines)
    """
    if not lyrics:
        return None, -1, 0

    total = len(lyrics)
    # Check if before first lyric
    if elapsed_time < lyrics[0].start:
        return lyrics[0], -1, total

    for idx, line in enumerate(lyrics):
        if line.start <= elapsed_time <= line.end:
            return line, idx, total
        if idx < total - 1 and line.end < elapsed_time < lyrics[idx + 1].start:
            # In-between lines: hold onto completed line or transition to next
            return line, idx, total

    # Past final lyric
    return lyrics[-1], total - 1, total


def get_visible_chars_count(line: LyricLine, current_time: float, char_delay: float) -> int:
    """
    Calculates how many characters of `line.text` should be revealed at `current_time`.
    """
    if current_time < line.start:
        return 0

    time_into_line = current_time - line.start
    if char_delay <= 0:
        return len(line.text)

    chars_to_show = int(time_into_line / char_delay)
    return min(len(line.text), max(0, chars_to_show))
