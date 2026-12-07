# stream
> The answer arriving live: deltas, repaint rate, and bubbles sealed as they are born.
> spec: none

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `__init__.py` | — | **facade** — marks tests/stream as a package. |
| `test_f4_frames.py` | — | F4 Stage 2: what may be RENDERED mid-stream, and the guarantee that a streamed turn still ends as byte-for-byte the answer today's code ships. |
| `test_f4_sealing.py` | — | F4 Stage 3: bubbles sealed as they are born, and the property that makes that safe. If the first test here fails, Stage 3 is wrong and Stage 2 still ships. |
| `test_f4_streaming.py` | `send_action`, `edit_text` | F4 Stage 2: the live bubble. Throttle mechanics, the pin, and the guarantee that a streamed turn still ends as byte-for-byte today's answer. |
| `test_f5_answer_shape.py` | `reply_text` | F5: a long answer arrives as several repliable bubbles. |
| `test_f6_bubble_shape.py` | — | bubble furniture: voice transcript inside each bubble, position marker, no leading `·`. |
| `test_f6_pacing.py` | — | pause BETWEEN bubbles (BUBBLE_GAP vs MIN_INTERVAL repaint floor; Lucas, 2026-07-28). |
| `test_stream_parse.py` | — | F4 Stage 1: claude's stream-json becomes deltas, and the turn still reassembles into exactly the answer the batch path would have produced. |
<!-- routing:end -->
