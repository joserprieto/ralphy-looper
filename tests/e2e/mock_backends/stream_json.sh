#!/bin/bash
echo '{"type":"system","subtype":"init","model":"mock-claude","tools":[],"session_id":"test"}'
echo '{"type":"stream_event","event":{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"Working..."}}}'
sleep 0.1
# shellcheck disable=SC2028
echo '{"type":"stream_event","event":{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"\nPHASE_COMPLETE"}}}'
# shellcheck disable=SC2028
echo '{"type":"assistant","message":{"content":[{"type":"text","text":"Working...\nPHASE_COMPLETE"}],"usage":{"input_tokens":100,"output_tokens":50}}}'
echo '{"type":"result","subtype":"success","cost_usd":0.01,"duration_ms":500,"num_turns":1}'
exit 0
