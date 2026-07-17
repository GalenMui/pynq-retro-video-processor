#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "usage: $0 ARTIFACT_DIR [SSH_HOST] [REMOTE_DIR]" >&2
  echo "  ARTIFACT_DIR must contain retro_video.bit, retro_video.hwh, and ARM retroctl" >&2
}

if [[ $# -lt 1 || $# -gt 3 ]]; then
  usage
  exit 2
fi

artifact_dir=$1
ssh_host=${2:-pynq}
remote_dir=${3:-/home/xilinx/retro-video}
script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
repo_root=$(cd "$script_dir/../.." && pwd)

if [[ ! $ssh_host =~ ^[A-Za-z0-9._-]+$ ]]; then
  echo "error: SSH_HOST must be an existing SSH config alias or simple hostname" >&2
  exit 2
fi
if [[ ! $remote_dir =~ ^/[A-Za-z0-9._/-]+$ || $remote_dir == / ]]; then
  echo "error: REMOTE_DIR must be a specific absolute path" >&2
  exit 2
fi

for name in retro_video.bit retro_video.hwh retroctl; do
  if [[ ! -f "$artifact_dir/$name" ]]; then
    echo "error: missing $artifact_dir/$name" >&2
    exit 2
  fi
done

ssh "$ssh_host" "mkdir -p '$remote_dir/overlay' '$remote_dir/bin' '$remote_dir/config' '$remote_dir/python'"
scp -p "$artifact_dir/retro_video.bit" "$artifact_dir/retro_video.hwh" \
  "$ssh_host:$remote_dir/overlay/"
scp -p "$artifact_dir/retroctl" "$ssh_host:$remote_dir/bin/"
scp -r "$repo_root/config/presets" "$ssh_host:$remote_dir/config/"
scp -r "$repo_root/python/retro_video" "$ssh_host:$remote_dir/python/"
ssh "$ssh_host" "chmod 0755 '$remote_dir/bin/retroctl' && ls -l '$remote_dir/overlay' '$remote_dir/bin'"

echo "Deployed explicit artifacts to $ssh_host:$remote_dir"
echo "Overlay loading is not automatic; follow docs/pynq_z2_bringup.md for the pinned design."
