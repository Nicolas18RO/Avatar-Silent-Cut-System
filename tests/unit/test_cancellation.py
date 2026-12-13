from app.infrastructure.ffmpeg.cancellation import CancellationToken


def test_cancellation_token_starts_active() -> None:
    token = CancellationToken()
    assert token.is_cancelled() is False


def test_cancellation_token_cancel_and_reset() -> None:
    token = CancellationToken()
    token.cancel()
    assert token.is_cancelled() is True
    token.reset()
    assert token.is_cancelled() is False
