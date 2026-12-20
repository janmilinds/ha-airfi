# shellcheck shell=bash

# script/hooks/setup/bootstrap.post.sh: Build the panel card and fetch its test browser while setup has network access
#
# VS Code's debug and test runners start Home Assistant and pytest without the develop and test hooks, and a Codex
# cloud task has no network after setup, so the card and the browser have to exist once bootstrap is done.

if command -v npm >/dev/null 2>&1; then
    log_header "Building the panel card"
    # shellcheck source=script/hooks/.lib/panel-card.sh
    source script/hooks/.lib/panel-card.sh
    log_header "Installing the browser for the panel card's tests"
    # shellcheck source=script/hooks/.lib/panel-card-deps.sh
    source script/hooks/.lib/panel-card-deps.sh
    # A firewalled setup, such as Copilot's, may block the browser's download; only the card's tests need it.
    npm --prefix frontend exec --no -- playwright install --only-shell chromium ||
        log_warning "The browser for the panel card's tests did not download — script/test fetches it again"
else
    log_warning "npm not found — script/develop and script/test build the panel card once Node is installed"
fi
