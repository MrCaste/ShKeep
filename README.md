<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/shkeep-logo-dark.png">
  <img src="docs/assets/shkeep-logo.png" alt="ShKeep — your secrets, your terminal" width="600">
</picture>

**A KeePass-like password manager for your terminal, written in pure bash.**

One encrypted file. One master password. No daemons, no cloud, no dependencies beyond `openssl`.

![Bash](https://img.shields.io/badge/bash-%E2%89%A54.3-4EAA25?logo=gnubash&logoColor=white)
![OpenSSL](https://img.shields.io/badge/encryption-AES--256-721412?logo=openssl&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20macOS-blue)
![License](https://img.shields.io/badge/license-MIT-green)

<img src="docs/screenshots/menu.png" alt="shkeep main menu" width="560">

</div>

---

## Table of contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [Security](#security)
- [Backups and recovery](#backups-and-recovery)
- [Updating the screenshots](#updating-the-screenshots)
- [Uninstall](#uninstall)
- [FAQ](#faq)
- [License](#license)

## Features

- 🔒 **Encrypted vault** with AES-256 and a key derived from your master password with PBKDF2-SHA256 (600,000 iterations).
- 🧠 **Nothing in plain text on disk.** Decrypted data only lives in memory while shkeep is running.
- 🗂️ **Entries** with a title, username, password and description.
- 👀 **List entries without revealing passwords.** Passwords are always shown as `••••••••`.
- 📋 **Copy a username or password to the clipboard**, automatically cleared after 20 seconds.
- ✏️ **Change the password or description** of any entry.
- 🗄️ **Several databases.** Create, switch between and delete vaults from the menu. Deleting one asks for its master password again.
- ⌨️ **Scriptable.** Every menu action can also be run as a command (`shkeep copy-pass GitHub`), without opening the menu.
- 🎲 **Random password generator** (20–128 characters, optional symbols), always mixing upper case, lower case and digits.
- ⏱️ **Auto-lock** after 5 minutes of inactivity.
- 🎨 **Colorful, easy-to-read interface** that degrades gracefully when colors are not available.
- 📦 **A single bash script.** Easy to read, audit and install.

## Screenshots

### Unlocking the vault

shkeep asks for the master password before showing the menu. After 3 failed attempts it exits.

<img src="docs/screenshots/unlock.png" alt="Unlocking the vault" width="640">

### Listing entries

All entries are shown in a table with passwords hidden. You can open any entry to see its details, and the password still stays hidden.

<img src="docs/screenshots/list.png" alt="Listing entries" width="860">

### Adding an entry

You can type the password yourself (it is asked twice) or let shkeep generate a strong one for you.

<img src="docs/screenshots/add.png" alt="Adding an entry" width="560">

### Copying a password

Pick an entry and its password goes straight to your clipboard. It is cleared after 20 seconds, but only if the clipboard still holds that password, so shkeep never wipes something else you copied in the meantime.

<img src="docs/screenshots/copy.png" alt="Copying a password" width="860">

### Generating a random password

Each character class gets its own color, which makes similar-looking characters like `O`/`0` or `l`/`1` easy to tell apart.

<img src="docs/screenshots/generator.png" alt="Password generator" width="480">

### Creating a database

Keep separate vaults (personal, work...), each with its own master password. Give it a name and it is stored next to your default vault, or give a full path. You can open it right away.

<img src="docs/screenshots/db-create.png" alt="Creating a database" width="820">

### Deleting a database

Pick a vault from the list. Before anything is deleted, shkeep asks for **that vault's master password again** and then for confirmation. A wrong password leaves the vault untouched.

<img src="docs/screenshots/db-delete.png" alt="Deleting a database" width="880">

### Commands without the menu

Every menu action can be run straight from your shell. shkeep only asks for the master password, does the job and exits.

<img src="docs/screenshots/cli.png" alt="Running shkeep commands without the menu" width="880">

## Installation

### Requirements

| Requirement | Notes |
|---|---|
| **bash ≥ 4.3** | Preinstalled on every modern Linux. On macOS, install a newer bash with `brew install bash`. |
| **OpenSSL ≥ 1.1.1** | Needed for `-pbkdf2`. Preinstalled on almost every system. |
| **Clipboard tool** *(optional)* | `wl-clipboard` on Wayland, `xclip` or `xsel` on X11. `pbcopy` on macOS is built in. Without one, everything except copying works. |

Install the clipboard tool if needed:

```bash
# Arch Linux
sudo pacman -S wl-clipboard    # or: xclip
# Debian / Ubuntu
sudo apt install wl-clipboard  # or: xclip
# Fedora
sudo dnf install wl-clipboard  # or: xclip
```

### Install

```bash
git clone https://github.com/MrCaste/ShKeep.git
cd ShKeep
./install.sh
```

That's it. `shkeep` is now available as a command anywhere on your system.

The installer checks your dependencies and then copies the script to `/usr/local/bin`. It asks for `sudo` only if that folder is not writable.

| Command | What it does |
|---|---|
| `./install.sh` | Installs system-wide in `/usr/local/bin` |
| `./install.sh --user` | Installs only for your user in `~/.local/bin` (no `sudo` needed) |
| `./install.sh --prefix DIR` | Installs in `DIR/bin` |
| `./install.sh --uninstall` | Removes shkeep (add `--user` or `--prefix` if you used them) |

If you install with `--user` and `~/.local/bin` is not in your `PATH`, the installer tells you which line to add to your shell configuration.

### Run without installing

```bash
./shkeep
```

## Usage

```bash
shkeep                  # open the default vault in the interactive menu
shkeep -f ~/work.db     # open (or create) another vault by path
shkeep -d work          # open the vault named "work" (~/.local/share/shkeep/work.db)
shkeep COMMAND [args]   # run a single action without the menu (see below)
shkeep -h               # help
shkeep -v               # version
```

### First run

The first time you run shkeep, no vault exists yet. It offers to create one and asks you to choose a **master password** (at least 8 characters, typed twice).

> [!WARNING]
> **There is no way to recover your data if you forget your master password.** Choose one you can remember, or write it down somewhere safe.

### Main menu

| Option | Action | Description |
|:---:|---|---|
| `1` | **List entries** | Shows every entry with its title, username and description. Passwords are hidden. Type a number to see the details of one entry. |
| `2` | **Add entry** | Asks for a title (required), username, password and description. The password can be typed or generated. |
| `3` | **Copy username** | Copies the username of an entry to the clipboard. |
| `4` | **Copy password** | Copies the password of an entry to the clipboard. |
| `5` | **Change password** | Replaces the password of an entry with a typed or generated one. |
| `6` | **Change description** | Opens the current description so you can edit it in place. |
| `7` | **Generate random password** | Generates a password without saving it, and lets you copy it. |
| `8` | **Delete entry** | Deletes an entry after asking for confirmation. |
| `9` | **Change master password** | Re-encrypts the vault with a new master password. |
| `10` | **Create database** | Creates a new vault from a name (stored in `~/.local/share/shkeep/NAME.db`) or a path, with its own master password. You can open it right away. |
| `11` | **Switch database** | Lists your vaults and opens another one after asking for its master password. |
| `12` | **Delete database** | Deletes a vault and its backup. You must type **its master password again** and confirm. If it is the open vault, shkeep closes. |
| `0` | **Quit** | Closes the vault. You can also type `q`. |

Every change is saved to disk immediately.

### Commands (without the menu)

Every action in the menu can also be run directly by passing it as arguments. shkeep does the job and exits, which makes it easy to use from scripts, aliases or keybindings.

`ENTRY` is the entry number (as shown by `list`) or its exact title (case-insensitive).

| Command | What it does |
|---|---|
| `shkeep list` | List entries (passwords hidden) |
| `shkeep show ENTRY` | Show the details of an entry |
| `shkeep add TITLE [-u USER] [-d DESC] [-p] [-l LEN] [-n] [-c]` | Add an entry. The password is generated, unless `-p` is given (then you type it) |
| `shkeep copy-user ENTRY` | Copy the username to the clipboard |
| `shkeep copy-pass ENTRY` | Copy the password to the clipboard |
| `shkeep set-pass ENTRY [-p] [-l LEN] [-n] [-c]` | Change the password (generated, or typed with `-p`) |
| `shkeep set-desc ENTRY "DESCRIPTION"` | Change the description (`""` clears it) |
| `shkeep delete ENTRY [-y]` | Delete an entry |
| `shkeep change-master` | Change the master password |
| `shkeep generate [-l LEN] [-n] [-c]` | Generate a random password (prints it, or copies it with `-c`) |
| `shkeep db list` | List the vaults in `~/.local/share/shkeep` |
| `shkeep db create [NAME]` | Create a new vault (default: the current one, `-f`/`-d`) |
| `shkeep db delete [NAME] [-y]` | Delete a vault. Always asks for its master password |

Flags: `-p` type the password · `-l LEN` length (20–128, default 20) · `-n` no symbols · `-c` copy the password to the clipboard · `-y` don't ask for confirmation. `NAME` is a vault name or a path containing a `/`.

Global options go **before** the command:

```bash
shkeep -d work list
shkeep -f ~/Sync/home.db copy-pass GitHub
shkeep add Netflix -u me@example.com -d "family account" -l 32 -c
shkeep db create personal
shkeep db delete personal
```

#### Passwords in commands

Passwords are **never** accepted as arguments, because arguments are visible to other users in `ps` and end up in your shell history. Instead:

- In a terminal, shkeep asks for them (without echoing).
- When stdin is not a terminal, they are read from **stdin, one per line, in order** (the master password first).
- `-P FILE` reads the master password from the first line of `FILE` (`-P -` means stdin).

```bash
# fully non-interactive: master password from a protected file
shkeep -P ~/.config/shkeep/pass copy-pass GitHub

# master password + the new entry's password, from stdin
printf '%s\n%s\n' "$MASTER" "$NEW_PASS" | shkeep add Router -p

# delete without any question (still needs the right master password)
shkeep -P ~/.config/shkeep/pass db delete old -y
```

Commands exit with `0` on success, `1` on errors (wrong password, entry not found...) and `2` on usage errors. When not run in a terminal, anything that needs a confirmation (`delete`, `db delete`) must be given `-y`.

## Configuration

shkeep is configured with environment variables. Add them to your `~/.bashrc` or `~/.zshrc` to make them permanent.

| Variable | Default | Description |
|---|---|---|
| `SHKEEP_DB` | `~/.local/share/shkeep/vault.db` | Path of the vault file |
| `SHKEEP_DATA_DIR` | `~/.local/share/shkeep` | Folder where named vaults (`-d NAME`, `db create NAME`) live |
| `SHKEEP_CLIP_TIMEOUT` | `20` | Seconds before the clipboard is cleared |
| `SHKEEP_IDLE_TIMEOUT` | `300` | Seconds of inactivity in the menu before shkeep locks and exits |
| `SHKEEP_COLOR` | `auto` | `auto` (colors only in a terminal), `always` or `never` |
| `NO_COLOR` | *(unset)* | If set, disables colors ([no-color.org](https://no-color.org)) |

Example:

```bash
export SHKEEP_DB="$HOME/Sync/passwords.db"
export SHKEEP_CLIP_TIMEOUT=10
```

## Security

### How your data is protected

| What | How |
|---|---|
| **Encryption** | AES-256-CBC through `openssl enc`, with a random salt for every save. |
| **Key derivation** | PBKDF2-HMAC-SHA256 with 600,000 iterations, which makes brute-forcing the master password very slow. |
| **Wrong password detection** | The decrypted content must start with a known header, otherwise the vault is not opened. |
| **No plain text on disk** | The vault is decrypted into memory only. Temporary files only ever contain encrypted data. |
| **Master password never exposed** | It is passed to `openssl` through a file descriptor, so it never appears in the process list (`ps`) or in environment variables. |
| **Safe saving** | The vault is written to a temporary file and then moved into place, so a crash never leaves a half-written vault. |
| **File permissions** | Every file is created with mode `600`, readable only by you. |
| **Clipboard** | Cleared automatically, and only if it still contains the copied value. |
| **Auto-lock** | shkeep exits after 5 minutes without input. |
| **Password generator** | Uses `/dev/urandom`, the operating system's cryptographically secure random source. |

### Limitations

shkeep is a small, readable tool, and it is honest about what it does not do:

- **It does not protect against malware running as your user.** Anything that can read your process memory, log your keystrokes or read your clipboard can get your passwords. This is true for most password managers.
- **AES-256-CBC is not authenticated encryption.** Someone with write access to your vault file could tamper with it (for example, corrupt entries) without shkeep noticing, although they still could not read it without the master password. Keep your vault in a folder only you can write to.
- **Bash cannot securely wipe memory.** Secrets are cleared from variables on exit, but bash gives no guarantees about copies left in memory.
- **It has not been audited.** For high-stakes secrets, consider a well-audited tool such as KeePassXC.

## Backups and recovery

Every time shkeep saves, it keeps the previous version of the vault as `vault.db.bak`, next to the vault. To restore it:

```bash
cp ~/.local/share/shkeep/vault.db.bak ~/.local/share/shkeep/vault.db
```

To back up your vault, just copy `vault.db` anywhere you like (a USB drive, a synced folder...). It is encrypted, so it is safe to store in the cloud as long as your master password is strong.

### Reading your vault without shkeep

The vault is a standard OpenSSL file, so you never depend on shkeep to get your data back:

```bash
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 \
    -in ~/.local/share/shkeep/vault.db
```

The first line is the `SHKEEP1` header. Every other line is one entry made of four tab-separated fields (title, username, password, description). Each field is base64 encoded, and `-` means the field is empty. To decode a field:

```bash
echo 'R2l0SHVi' | base64 -d    # → GitHub
```

## Updating the screenshots

The screenshots in this README are generated from the real program, using throwaway demo vaults (your vault and your clipboard are never touched). After changing the interface, regenerate them with:

```bash
docs/screenshots/make-screenshots.py            # every screenshot
docs/screenshots/make-screenshots.py menu cli   # only some of them
```

It needs `python3`, `chromium`, the JetBrains Mono font and an emoji font. The scenes it can regenerate are `unlock`, `menu`, `db-create`, `db-delete` and `cli`.

## Uninstall

```bash
./install.sh --uninstall          # or: ./install.sh --user --uninstall
```

Your vault is **never** deleted by the uninstaller. To remove it too:

```bash
rm -rf ~/.local/share/shkeep
```

## FAQ

<details>
<summary><b>Can I have more than one vault?</b></summary>

Yes. Create them from the menu (option `10`) or with `shkeep db create NAME`, switch between them with option `11`, and open one directly with `shkeep -d NAME` or `shkeep -f path/to/other.db`. Each vault has its own master password.
</details>

<details>
<summary><b>Can I sync my vault between computers?</b></summary>

Yes. Put the vault in a synced folder (Syncthing, Nextcloud, Dropbox...) and point `SHKEEP_DB` to it. Avoid editing it on two computers at the same time.
</details>

<details>
<summary><b>Copying does not work.</b></summary>

Install a clipboard tool: `wl-clipboard` on Wayland, or `xclip`/`xsel` on X11. Over SSH there is usually no graphical clipboard, so copying is not available there.
</details>

<details>
<summary><b>Why can't I see the passwords in the list?</b></summary>

On purpose. Passwords never appear on screen, so nobody can read them over your shoulder and they never end up in your terminal scrollback. Copy them to the clipboard instead.
</details>

<details>
<summary><b>Why is unlocking a bit slow?</b></summary>

The 600,000 PBKDF2 iterations take a fraction of a second on purpose. That delay is negligible for you, but it makes guessing your master password extremely slow for an attacker.
</details>

## License

Released under the [MIT License](LICENSE).
