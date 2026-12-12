# shellcheck shell=bash

# script/hooks/setup/bootstrap.post.sh: Build the panel card while setup still has network access
#
# VS Code's debug and test runners start Home Assistant and pytest without the develop and test hooks, and a Codex
# cloud task has no network after setup, so the card has to exist once bootstrap is done.

if command -v npm >/dev/null 2>&1; then
    log_header "Building the panel card"
    # shellcheck source=script/hooks/.lib/panel-card.sh
    source script/hooks/.lib/panel-card.sh
else
    log_warning "npm not found — script/develop and script/test build the panel card once Node is installed"
fi
