"""
Terminal interface renderer using Rich for TikTok-style centered typewriter lyrics.
"""
from typing import Optional, List
from rich.console import Console  # type: ignore
from rich.live import Live  # type: ignore
from rich.panel import Panel  # type: ignore
from rich.text import Text  # type: ignore
from rich.align import Align  # type: ignore
from rich.layout import Layout  # type: ignore
from rich.progress_bar import ProgressBar  # type: ignore

from src.config import (
    THEME_TITLE_COLOR,
    THEME_ACCENT_COLOR,
    THEME_LYRIC_ACTIVE_COLOR,
    THEME_LYRIC_DONE_COLOR,
    THEME_LYRIC_SUBTLE_COLOR,
    THEME_PROGRESS_BAR_COLOR,
    THEME_BOX_BORDER,
)
from src.lyrics import LyricLine, SongData, calculate_char_delay, get_visible_chars_count


class LyricsTerminalRenderer:
    """
    Renders synchronized typewriter lyrics cleanly centered in the terminal window.
    """

    def __init__(self, song: SongData):
        self.song = song
        self.console = Console()

    def build_frame(
        self,
        elapsed_time: float,
        is_paused: bool = False,
        status_message: Optional[str] = None,
    ) -> Layout:
        """
        Constructs the Rich Layout for a single video frame at `elapsed_time`.
        """
        term_height = self.console.height
        term_width = self.console.width

        # Determine active line and past scrolling history (Spotify-style)
        total_lines = len(self.song.lyrics)
        active_line: Optional[LyricLine] = None
        past_history: List[LyricLine] = []

        active_idx = -1
        for idx, line in enumerate(self.song.lyrics):
            if line.start <= elapsed_time <= line.end:
                active_idx = idx
                active_line = line
                break
            elif elapsed_time < line.start:
                active_idx = idx - 1
                break

        if active_idx == -1 and elapsed_time > self.song.total_duration and total_lines > 0:
            active_idx = total_lines - 1

        if active_line is not None:
            # Active line is typing; past history is lines preceding active_idx
            start_hist = max(0, active_idx - 2)
            past_history = self.song.lyrics[start_hist:active_idx]
        elif active_idx >= 0:
            # Between lines: last completed line becomes part of active history
            start_hist = max(0, active_idx - 1)
            past_history = self.song.lyrics[start_hist : active_idx + 1]

        # Calculate typewriter animation state for active line
        current_lyric_text = Text()
        if active_line:
            char_delay = calculate_char_delay(active_line)
            visible_count = get_visible_chars_count(active_line, elapsed_time, char_delay)
            full_text = active_line.text
            typed_part = full_text[:visible_count]

            if visible_count < len(full_text):
                # Currently typing: show typed characters + dynamic cursor
                current_lyric_text.append(typed_part, style=THEME_LYRIC_ACTIVE_COLOR)
                # Soft pulse cursor
                cursor_char = "▌" if int(elapsed_time * 8) % 2 == 0 else " "
                current_lyric_text.append(cursor_char, style="bold bright_cyan")
            else:
                # Fully typed: display in vibrant completion color
                current_lyric_text.append(full_text, style=THEME_LYRIC_DONE_COLOR)
        else:
            current_lyric_text.append("♪ ♪ ♪", style=THEME_LYRIC_SUBTLE_COLOR)

        # Build Title Header
        title_text = Text()
        title_text.append("🎵 ", style="bold yellow")
        title_text.append(self.song.title, style=THEME_TITLE_COLOR)
        if is_paused:
            title_text.append("  [PAUSED]", style="bold yellow")

        # Progress Bar & Time Formatting
        duration = max(1.0, self.song.total_duration)
        clamped_time = min(duration, max(0.0, elapsed_time))
        prog_percent = clamped_time / duration

        mins_cur, secs_cur = divmod(int(clamped_time), 60)
        mins_tot, secs_tot = divmod(int(duration), 60)
        time_str = f" {mins_cur:02d}:{secs_cur:02d} / {mins_tot:02d}:{secs_tot:02d} "

        progress_render = ProgressBar(
            total=100,
            completed=prog_percent * 100,
            width=min(30, max(10, term_width - 30)),
            complete_style=THEME_PROGRESS_BAR_COLOR,
            finished_style=THEME_PROGRESS_BAR_COLOR,
        )

        header_text = Text()
        header_text.append(f"{time_str}", style="dim white")

        # Control Guide Footer
        controls_text = Text()
        if status_message:
            controls_text.append(f"● {status_message}  │  ", style="bold yellow")
        controls_text.append("[P] Pause/Resume   [R] Restart   [←/→] Seek 5s   [Q] Quit", style="dim cyan")

        # Calculate vertical padding for vertical centering
        max_history_lines = 2
        content_lines = max_history_lines + 4  # Title, progress, 2 history lines, active, footer
        top_padding = max(1, (term_height - content_lines - 4) // 2)

        # Assemble layout grid
        main_content = Text()
        main_content.append("\n" * top_padding)

        # Render Past History Stack (up to 2 lines with scrolling gradient)
        num_padding_needed = max_history_lines - len(past_history)
        for _ in range(num_padding_needed):
            main_content.append("\n\n")

        for idx, hist_line in enumerate(past_history):
            # Gradient style: older line is darker, most recent past line is subtle white
            is_most_recent = (idx == len(past_history) - 1)
            hist_style = THEME_LYRIC_SUBTLE_COLOR if is_most_recent else "dim bright_black"
            main_content.append(hist_line.text + "\n\n", style=hist_style)

        # Active Line (Types in seamlessly below history stack)
        main_content.append_text(current_lyric_text)
        main_content.append("\n")

        aligned_body = Align.center(main_content, vertical="middle")

        header_combined = Layout(name="header", size=3)
        header_combined.update(
            Align.center(
                Text.assemble(title_text, "\n", header_text)
            )
        )

        panel = Panel(
            aligned_body,
            title=title_text,
            subtitle=controls_text,
            border_style=THEME_BOX_BORDER,
            expand=True,
        )

        layout = Layout()
        layout.update(panel)
        return layout
