#!/bin/sh
# Research Wrapped installer for Mac (it works on Linux too). Paste this into Terminal:
#
#   curl -LsSf https://raw.githubusercontent.com/hareshsuppiah/research-wrapped-2026/main/install.sh | sh
#
# Everything goes into one folder, "Research Wrapped" in your home folder. It needs no
# administrator password and changes nothing outside that folder. To remove it all, delete
# the folder. Running the same line again updates the program, keeps your settings and saved
# lookups, and makes the video again.
#
# For testing: RW_DIR (install folder), RW_SOURCE (copy the program from this folder instead
# of downloading it), RW_YES=1 (don't ask anything), RW_ARGS (extra options for wrapped.py).

set -eu

REPO="hareshsuppiah/research-wrapped-2026"
NODE_LINE="latest-v24.x"

say() { printf '%s\n' "$*"; }
fail() {
	printf '\n%s\n' "$*" >&2
	exit 1
}

main() {
	DIR="${RW_DIR:-$HOME/Research Wrapped}"
	TOOLS="$DIR/.tools"
	# Never write into someone's own folder that happens to have the same name
	if [ -d "$DIR" ] && [ ! -f "$DIR/wrapped.py" ] && [ -n "$(ls -A "$DIR")" ]; then
		fail "There's already a folder at $DIR that isn't Research Wrapped. Rename or move it, then paste the line again."
	fi

	say ""
	say "Research Wrapped will be set up in: $DIR"
	say ""
	say "Into that folder only, it downloads:"
	say "  - the Research Wrapped program, from github.com/$REPO"
	say "  - uv, which runs the Python part, from astral.sh. uv then downloads Python."
	say "  - Node.js, which makes the video, from nodejs.org (checked against its published checksum)"
	say "  - the video tools: Remotion and the packages it needs, from npmjs.com, and a"
	say "    copy of Chrome with no window that Remotion uses to draw the frames"
	say ""
	say "You need about 1.5 GB of free space. No administrator password is needed and nothing outside"
	say "the folder is changed. To remove everything later, delete the folder."
	say ""
	if [ -z "${RW_YES:-}" ]; then
		printf 'Press Enter to continue, or Ctrl+C to stop. '
		read -r _ </dev/tty || fail "Couldn't read the keyboard. Run this in Terminal."
	fi

	command -v curl >/dev/null || fail "curl is missing, so nothing can be downloaded."
	command -v tar >/dev/null || fail "tar is missing, so the downloads can't be unpacked."
	tmp=$(mktemp -d)
	trap 'rm -rf "$tmp"' EXIT
	trap 'exit 130' INT TERM
	mkdir -p "$DIR" "$TOOLS"

	# 1. The program. Your settings (config.toml), lookups (data/) and videos (out/) are kept.
	if [ -n "${RW_SOURCE:-}" ]; then
		say "Copying the program from $RW_SOURCE..."
		(
			cd "$RW_SOURCE"
			# BSD tar also matches ./data in nested directories. Filter top-level paths here.
			set --
			for entry in ./.[!.]* ./..?* ./*; do
				case "$entry" in
					./.git|./.venv|./.tools|./data|./out|./config.toml) continue ;;
				esac
				if [ -e "$entry" ] || [ -L "$entry" ]; then
					set -- "$@" "$entry"
				fi
			done
			tar -cf - --exclude ./video/node_modules --exclude ./video/src/data/wrapped.json \
				--exclude './video/public/*.wav' "$@"
		) | tar -xf - -C "$DIR"
	else
		say "Downloading the program..."
		curl -fsSL "https://codeload.github.com/$REPO/tar.gz/refs/heads/main" -o "$tmp/program.tgz" ||
			fail "Couldn't download the program. Check your internet connection and try again."
		tar -xzf "$tmp/program.tgz" -C "$DIR" --strip-components=1
	fi

	# 2. uv, kept in the folder. "Unmanaged" means it changes nothing else: no PATH or shell
	# settings, and no install record in ~/.config.
	if [ ! -x "$TOOLS/bin/uv" ]; then
		say "Installing uv..."
		curl -LsSf https://astral.sh/uv/install.sh -o "$tmp/uv-install.sh" ||
			fail "Couldn't download uv. Check your internet connection and try again."
		# Its messages only matter if it fails (it warns when you have your own uv, which is fine)
		UV_UNMANAGED_INSTALL="$TOOLS/bin" sh "$tmp/uv-install.sh" </dev/null >"$tmp/uv-install.log" 2>&1 || {
			cat "$tmp/uv-install.log" >&2
			fail "uv didn't install (see above)."
		}
	fi

	# 3. Node.js, the official build for this computer, checked against nodejs.org's checksums
	if [ ! -x "$TOOLS/node/bin/node" ]; then
		case "$(uname -s)" in
		Darwin) os=darwin ;;
		Linux) os=linux ;;
		*) fail "This installer is for Mac and Linux. On Windows, use install.ps1 (see the README)." ;;
		esac
		case "$(uname -m)" in
		arm64 | aarch64) arch=arm64 ;;
		x86_64 | amd64) arch=x64 ;;
		*) fail "Node.js has no build for this processor ($(uname -m))." ;;
		esac
		say "Installing Node.js..."
		base="https://nodejs.org/dist/$NODE_LINE"
		curl -fsSL "$base/SHASUMS256.txt" -o "$tmp/SHASUMS256.txt" || fail "Couldn't reach nodejs.org."
		line=$(grep " node-v[0-9.]*-$os-$arch\.tar\.gz\$" "$tmp/SHASUMS256.txt") ||
			fail "nodejs.org has no Node.js download for $os-$arch."
		want=${line%% *}
		file=${line##* }
		curl -fsSL "$base/$file" -o "$tmp/$file" || fail "Couldn't download Node.js."
		got=$( (shasum -a 256 "$tmp/$file" 2>/dev/null || sha256sum "$tmp/$file") | cut -d' ' -f1)
		[ "$got" = "$want" ] || fail "The Node.js download doesn't match its published checksum, so it wasn't used."
		mkdir -p "$tmp/node"
		tar -xzf "$tmp/$file" -C "$tmp/node" --strip-components=1
		rm -rf "$TOOLS/node"
		mv "$tmp/node" "$TOOLS/node"
	fi

	# 4. Make the video. Python, packages and caches all stay in the folder too. These settings
	# last only while this runs. Settings from your own Python or Node.js work are ignored here.
	unset PYTHONPATH PYTHONHOME VIRTUAL_ENV NODE_OPTIONS NODE_PATH
	PATH="$TOOLS/node/bin:$TOOLS/bin:$PATH"
	UV_PYTHON_INSTALL_DIR="$TOOLS/python"
	UV_PYTHON_PREFERENCE=only-managed
	UV_CACHE_DIR="$TOOLS/uv-cache"
	npm_config_cache="$TOOLS/npm-cache"
	export PATH UV_PYTHON_INSTALL_DIR UV_PYTHON_PREFERENCE UV_CACHE_DIR npm_config_cache
	cd "$DIR"
	say ""
	if [ -n "${RW_YES:-}" ]; then
		# shellcheck disable=SC2086 # RW_ARGS is a list of options
		uv run python wrapped.py ${RW_ARGS:-} </dev/null
	else
		uv run python wrapped.py --open </dev/tty
	fi
	say ""
	say "To make it again, or to update it, paste the same line into Terminal."
}

main "$@"
