#!/usr/bin/env bash
# Install the exact upstream Linux x64 build on an ephemeral Ubuntu runner.
set -euo pipefail
name=blender-4.3.2-linux-x64
sum=4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6
store="$HOME/blender-download"   # kept by the workflow's cache step, so blender.org is asked once, not once per runner
file="$store/$name.tar.xz"
mkdir -p "$store"
sudo apt-get update -qq
sudo apt-get install -y --no-install-recommends libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libsm6 libxkbcommon0 libxext6 libx11-6 libxrandr2 libxinerama1 libxcursor1 libfontconfig1 libice6 libgomp1
if [ -f "$file" ] && echo "$sum  $file" | sha256sum -c -; then
  echo "Using the saved Blender download"
else
  rm -f "$file"
  curl --proto '=https' -fsSL --retry 3 --max-time 240 "https://download.blender.org/release/Blender4.3/$name.tar.xz" -o "$file"
  echo "$sum  $file" | sha256sum -c -
fi
tar -xJf "$file" -C "$RUNNER_TEMP"
"$RUNNER_TEMP/$name/blender" --version
echo "$RUNNER_TEMP/$name" >> "$GITHUB_PATH"
