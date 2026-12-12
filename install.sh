#!/usr/bin/env bash
#
# install.sh - Installs (or uninstalls) shkeep so it is available as a global command.
#
# Usage:
#   ./install.sh               Install system-wide in /usr/local/bin (uses sudo if needed)
#   ./install.sh --user        Install for the current user only in ~/.local/bin
#   ./install.sh --prefix DIR  Install in DIR/bin
#   ./install.sh --uninstall   Remove shkeep (combine with --user or --prefix if used to install)
#
# Your password database (~/.local/share/shkeep) is never touched.

set -euo pipefail

NAME="shkeep"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$SRC_DIR/$NAME"
PREFIX="/usr/local"
MODE="install"

if [[ -t 1 ]]; then
    B=$'\e[1m'; D=$'\e[2m'; R=$'\e[91m'; G=$'\e[92m'; Y=$'\e[93m'; C=$'\e[96m'; N=$'\e[0m'
else
    B=""; D=""; R=""; G=""; Y=""; C=""; N=""
fi

ok()   { printf ' %s✔%s %s\n' "$G$B" "$N" "$*"; }
info() { printf ' %sℹ%s %s\n' "$C$B" "$N" "$*"; }
warn() { printf ' %s⚠%s %s\n' "$Y$B" "$N" "$*"; }
die()  { printf ' %s✘ %s%s\n' "$R$B" "$*" "$N" >&2; exit 1; }

usage() {
    sed -n '3,12p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

while (( $# )); do
    case $1 in
        --user)       PREFIX="$HOME/.local" ;;
        --prefix)     [[ $# -ge 2 ]] || die "--prefix requires a directory"; PREFIX=$2; shift ;;
        --prefix=*)   PREFIX=${1#*=} ;;
        --uninstall)  MODE="uninstall" ;;
        -h|--help)    usage; exit 0 ;;
        *)            die "Unknown option: $1 (see --help)" ;;
    esac
    shift
done

BIN_DIR="$PREFIX/bin"
TARGET="$BIN_DIR/$NAME"

# Runs a command with sudo only when the target directory is not writable
run() {
    local dir=$BIN_DIR
    while [[ ! -d $dir ]]; do dir=$(dirname "$dir"); done
    if [[ -w $dir ]]; then
        "$@"
    elif command -v sudo >/dev/null; then
        info "Administrator permissions are needed to write to $BIN_DIR"
        sudo "$@"
    else
        die "$BIN_DIR is not writable and sudo is not available. Try: ./install.sh --user"
    fi
}

check_deps() {
    local missing=()
    if (( BASH_VERSINFO[0] < 4 || (BASH_VERSINFO[0] == 4 && BASH_VERSINFO[1] < 3) )); then
        die "bash >= 4.3 is required (found $BASH_VERSION)"
    fi
    for cmd in openssl base64 tr head sed mktemp; do
        command -v "$cmd" >/dev/null || missing+=("$cmd")
    done
    (( ${#missing[@]} == 0 )) || die "Missing required commands: ${missing[*]}"

    if ! openssl enc -aes-256-cbc -pbkdf2 -iter 1 -md sha256 -pass pass:x </dev/null >/dev/null 2>&1; then
        die "Your openssl does not support -pbkdf2 (OpenSSL >= 1.1.1 is required)"
    fi
    ok "Dependencies: bash $BASH_VERSION, $(openssl version | cut -d' ' -f1-2)"

    if command -v wl-copy >/dev/null || command -v xclip >/dev/null \
        || command -v xsel >/dev/null || command -v pbcopy >/dev/null; then
        ok "Clipboard tool found"
    else
        warn "No clipboard tool found. Install ${B}wl-clipboard${N} (Wayland), ${B}xclip${N} or ${B}xsel${N} (X11)"
        warn "to be able to copy usernames and passwords. Everything else works without it."
    fi
}

do_install() {
    [[ -f $SRC ]] || die "Cannot find $SRC. Run this script from the shkeep repository."
    printf '\n %sInstalling %sshkeep%s\n\n' "$B" "$C" "$N"
    check_deps

    run mkdir -p "$BIN_DIR"
    run rm -f "$TARGET"
    run install -m 755 "$SRC" "$TARGET"
    ok "Installed to $B$TARGET$N"

    if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
        warn "$BIN_DIR is not in your PATH. Add this line to your ~/.bashrc or ~/.zshrc:"
        printf '\n     %sexport PATH="%s:$PATH"%s\n\n' "$C" "$BIN_DIR" "$N"
    else
        printf '\n %sDone!%s Run %sshkeep%s to get started %s(shkeep -h for help)%s\n\n' \
            "$G$B" "$N" "$C$B" "$N" "$D" "$N"
    fi
}

do_uninstall() {
    printf '\n %sUninstalling %sshkeep%s\n\n' "$B" "$C" "$N"
    if [[ -e $TARGET || -L $TARGET ]]; then
        run rm -f "$TARGET"
        ok "Removed $TARGET"
    else
        warn "shkeep is not installed in $BIN_DIR"
    fi
    info "Your database in ${B}~/.local/share/shkeep${N} was not touched. Delete it manually if you want."
    echo
}

case $MODE in
    install)   do_install ;;
    uninstall) do_uninstall ;;
esac
