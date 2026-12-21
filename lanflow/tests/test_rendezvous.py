"""Zero-capacity sends are offers, never completed buffered writes."""
import threading

import pytest

from lanflow.errors import LanFlowError
from lanflow.interpreter import CancelToken, Channel


@pytest.mark.parametrize("receive", ["poll", "recv", "recv_cancel", "close"])
def test_sender_waits_for_its_own_handoff(receive):
    channel = Channel(0)
    offered = threading.Event()
    channel.register_select(offered)
    result = []

    def send():
        try:
            channel.send(42)
            result.append("delivered")
        except LanFlowError as exc:
            result.append(str(exc))

    sender = threading.Thread(target=send, daemon=True)
    sender.start()
    try:
        assert offered.wait(3)
        assert not result
        if receive == "poll":
            assert channel.try_recv() == (True, 42)
        elif receive == "recv":
            assert channel.recv() == 42
        elif receive == "recv_cancel":
            received = channel.recv_cancel(CancelToken())
            assert received.present and received.value == 42
        else:
            channel.close()
        sender.join(timeout=3)
        assert not sender.is_alive()
        assert result == (["send on closed channel"] if receive == "close" else ["delivered"])
        assert channel.try_recv() == (False, None)
    finally:
        channel.close()
        sender.join(timeout=3)


def test_negative_capacity_still_rejected_and_buffered_close_drains():
    with pytest.raises(LanFlowError, match="negative channel capacity"):
        Channel(-1)
    channel = Channel(1)
    channel.send(17)
    channel.close()
    assert channel.recv() == 17
    assert channel.recv() is None
