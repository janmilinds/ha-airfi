# shellcheck shell=bash

# .devcontainer/hooks/update-content.post.sh: Install the system libraries the browser for the panel card's tests needs
#
# Runs after bootstrap, which installs the Playwright version that decides which packages these are.

if [[ -x frontend/node_modules/.bin/playwright ]]; then
    print_info "Installing the system libraries for the panel card's tests..."
    npm --prefix frontend exec --no -- playwright install-deps chromium-headless-shell ||
        print_info "Not installed. To try again: npm --prefix frontend exec -- playwright install-deps chromium-headless-shell"
fi
