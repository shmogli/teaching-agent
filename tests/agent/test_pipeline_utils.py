"""
Unit tests for pipeline helper functions:
  - _duration_label  (Python timestamp arithmetic)
  - _citation_key    (YouTube URL normalisation)

No external services required — pure logic only.
"""
import pytest
from src.agent.orchestrator.pipeline import _duration_label, _citation_key


# ---------------------------------------------------------------------------
# _duration_label
# ---------------------------------------------------------------------------

class TestDurationLabel:
    # MM:SS format
    def test_mmss_basic(self):
        assert _duration_label("12:34", "17:02") == " (4 min)"

    def test_mmss_short_clip(self):
        # 30 seconds — rounds up to 1 min
        assert _duration_label("5:00", "5:30") == " (1 min)"

    def test_mmss_zero_start(self):
        assert _duration_label("0:00", "3:00") == " (3 min)"

    # H:MM:SS format — the bug that was fixed
    def test_hmmss_basic(self):
        # 1h12m34s → 1h16m02s  =  208 seconds ≈ 3 min
        assert _duration_label("1:12:34", "1:16:02") == " (3 min)"

    def test_hmmss_cross_hour_boundary(self):
        # 0:58:00 → 1:02:00  =  4 minutes
        assert _duration_label("0:58:00", "1:02:00") == " (4 min)"

    def test_hmmss_long_clip(self):
        # 0:00:00 → 0:10:00  =  10 minutes
        assert _duration_label("0:00:00", "0:10:00") == " (10 min)"

    # Edge / error cases
    def test_empty_end_returns_empty(self):
        assert _duration_label("12:34", "") == ""

    def test_empty_start_returns_empty(self):
        assert _duration_label("", "17:02") == ""

    def test_end_before_start_returns_empty(self):
        assert _duration_label("17:02", "12:34") == ""

    def test_same_start_and_end_returns_empty(self):
        assert _duration_label("12:34", "12:34") == ""

    def test_garbage_input_returns_empty(self):
        assert _duration_label("not-a-time", "also-bad") == ""


# ---------------------------------------------------------------------------
# _citation_key  (YouTube URL normalisation)
# ---------------------------------------------------------------------------

VIDEO_ID = "q6WsatuJYpU"

class TestCitationKey:
    def test_youtube_watch_url(self):
        url = f"https://www.youtube.com/watch?v={VIDEO_ID}"
        assert _citation_key(url) == f"yt:{VIDEO_ID}"

    def test_youtube_watch_url_with_timestamp(self):
        url = f"https://www.youtube.com/watch?v={VIDEO_ID}&t=42s"
        assert _citation_key(url) == f"yt:{VIDEO_ID}"

    def test_youtu_be_url(self):
        url = f"https://youtu.be/{VIDEO_ID}"
        assert _citation_key(url) == f"yt:{VIDEO_ID}"

    def test_youtu_be_with_timestamp(self):
        url = f"https://youtu.be/{VIDEO_ID}?t=754s"
        assert _citation_key(url) == f"yt:{VIDEO_ID}"

    def test_youtube_embed(self):
        url = f"https://www.youtube.com/embed/{VIDEO_ID}"
        assert _citation_key(url) == f"yt:{VIDEO_ID}"

    def test_youtube_shorts(self):
        url = f"https://www.youtube.com/shorts/{VIDEO_ID}"
        assert _citation_key(url) == f"yt:{VIDEO_ID}"

    def test_same_video_different_formats_equal(self):
        """The whole point: all URL forms for the same video share one key."""
        forms = [
            f"https://www.youtube.com/watch?v={VIDEO_ID}",
            f"https://www.youtube.com/watch?v={VIDEO_ID}&t=42s",
            f"https://youtu.be/{VIDEO_ID}",
            f"https://youtu.be/{VIDEO_ID}?t=754s",
            f"https://www.youtube.com/embed/{VIDEO_ID}",
        ]
        keys = {_citation_key(u) for u in forms}
        assert len(keys) == 1, f"Expected 1 unique key, got {keys}"

    def test_different_videos_differ(self):
        url_a = f"https://www.youtube.com/watch?v={VIDEO_ID}"
        url_b = "https://www.youtube.com/watch?v=DIFFERENT_ID"
        assert _citation_key(url_a) != _citation_key(url_b)

    def test_non_youtube_url(self):
        url = "https://doi.org/10.1038/323533a0"
        key = _citation_key(url)
        assert key == "https://doi.org/10.1038/323533a0"

    def test_non_youtube_strips_query_params(self):
        url = "https://example.com/paper?ref=1&utm=x"
        key = _citation_key(url)
        assert "ref=1" not in key
        assert "example.com" in key

    def test_empty_url_fallback(self):
        # Should not raise — falls back to the input
        key = _citation_key("")
        assert isinstance(key, str)
