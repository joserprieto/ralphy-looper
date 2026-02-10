#!/bin/bash
COUNTER_FILE="${1}.counter"
COUNT=0
if [[ -f "${COUNTER_FILE}" ]]; then
    COUNT=$(cat "${COUNTER_FILE}")
fi
COUNT=$((COUNT + 1))
echo "${COUNT}" > "${COUNTER_FILE}"
if [[ "${COUNT}" -le 2 ]]; then
    echo "Flaky error attempt ${COUNT}" >&2
    exit 1
fi
echo "Success after ${COUNT} attempts"
echo "PHASE_COMPLETE"
exit 0
