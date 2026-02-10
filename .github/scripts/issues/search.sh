#!/usr/bin/env bash
# ====================================================================================
# search.sh - Searches for open issues by labels
# ====================================================================================
#
# Searches for open issues in the repository that match the given labels.
# Returns issue numbers, one per line.
#
# Usage:
#   search.sh --labels "label1,label2"
#
# Arguments:
#   --labels  (required)  Comma-separated list of labels to filter by
#
# Environment:
#   GITHUB_TOKEN or GH_TOKEN must be set for authentication.
#
# Output:
#   Prints matching issue numbers to stdout, one per line.
#   Prints nothing if no matching issues are found.
#
# Exit codes:
#   0 - Search completed (even if no results)
#   1 - Missing arguments or search failed
#
# ====================================================================================

set -euo pipefail

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Setup
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
source "${SCRIPT_DIR}/lib/common.sh"

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Argument Parsing
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

LABELS=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --labels)
            LABELS="$2"
            shift 2
            ;;
        *)
            log_error "Unknown argument: $1"
            log_error "Usage: search.sh --labels \"label1,label2\""
            exit 1
            ;;
    esac
done

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Validation
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if [[ -z "${LABELS}" ]]; then
    log_error "Missing required argument: --labels"
    exit 1
fi

check_prerequisites

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Search Issues
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

log_info "Searching for open issues with labels: ${LABELS}"

# gh issue list returns issues matching ALL specified labels
RESULTS="$(gh issue list \
    --repo "${REPO}" \
    --label "${LABELS}" \
    --state open \
    --json number \
    --jq '.[].number' \
    2>/dev/null || true)"

if [[ -z "${RESULTS}" ]]; then
    log_info "No open issues found matching labels: ${LABELS}"
    exit 0
fi

COUNT="$(echo "${RESULTS}" | wc -l | tr -d ' ')"
log_info "Found ${COUNT} open issue(s) matching labels: ${LABELS}"

# Output issue numbers to stdout
echo "${RESULTS}"
