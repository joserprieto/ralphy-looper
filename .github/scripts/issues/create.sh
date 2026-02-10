#!/usr/bin/env bash
# ====================================================================================
# create.sh - Creates a GitHub issue with title, body, and labels
# ====================================================================================
#
# Creates a new issue in the repository using the GitHub CLI.
#
# Usage:
#   create.sh --title "..." --body "..." --labels "label1,label2"
#
# Arguments:
#   --title   (required)  Issue title
#   --body    (required)  Issue body (Markdown supported)
#   --labels  (optional)  Comma-separated list of labels
#
# Environment:
#   GITHUB_TOKEN or GH_TOKEN must be set for authentication.
#
# Output:
#   Prints the issue number to stdout on success.
#
# Exit codes:
#   0 - Issue created successfully
#   1 - Missing arguments or creation failed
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

TITLE=""
BODY=""
LABELS=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --title)
            TITLE="$2"
            shift 2
            ;;
        --body)
            BODY="$2"
            shift 2
            ;;
        --labels)
            LABELS="$2"
            shift 2
            ;;
        *)
            log_error "Unknown argument: $1"
            log_error "Usage: create.sh --title \"...\" --body \"...\" --labels \"label1,label2\""
            exit 1
            ;;
    esac
done

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Validation
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if [[ -z "${TITLE}" ]]; then
    log_error "Missing required argument: --title"
    exit 1
fi

if [[ -z "${BODY}" ]]; then
    log_error "Missing required argument: --body"
    exit 1
fi

check_prerequisites

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Create Issue
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

log_info "Creating issue: ${TITLE}"

GH_ARGS=(
    issue create
    --repo "${REPO}"
    --title "${TITLE}"
    --body "${BODY}"
)

if [[ -n "${LABELS}" ]]; then
    GH_ARGS+=(--label "${LABELS}")
fi

ISSUE_URL="$(gh "${GH_ARGS[@]}")"

if [[ -z "${ISSUE_URL}" ]]; then
    log_error "Failed to create issue."
    exit 1
fi

# Extract issue number from the URL (e.g., https://github.com/owner/repo/issues/42 -> 42)
ISSUE_NUMBER="$(basename "${ISSUE_URL}")"

log_success "Issue #${ISSUE_NUMBER} created: ${ISSUE_URL}"

# Print just the issue number to stdout for programmatic use
echo "${ISSUE_NUMBER}"
