# shellcheck shell=bash

# script/hooks/.lib/panel-card.sh: Build the panel card in place when it is missing or older than its sources
#
# Sourced by the bootstrap, develop and test hooks: the built card is not committed, and Home Assistant reads it at
# startup.

panel_card="custom_components/airfi_home/frontend/airfi-home-panel-card.js"
panel_card_sources=(frontend/src frontend/package.json frontend/package-lock.json frontend/tsconfig.json)
if [[ ! -f $panel_card || -n "$(find "${panel_card_sources[@]}" -newer "$panel_card" -print -quit)" ]]; then
    script/build --in-place
fi
unset panel_card panel_card_sources
