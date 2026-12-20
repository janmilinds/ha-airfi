# shellcheck shell=bash
# shellcheck disable=SC2034 # read by the lint hooks that source this file

# script/hooks/.lib/panel-card-prettier.sh: The panel card's files Prettier formats, for the lint and lint-check hooks

panel_card_prettier_paths=("frontend/**/*.{ts,json}" "!frontend/package-lock.json")
