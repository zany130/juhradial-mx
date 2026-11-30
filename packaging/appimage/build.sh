#!/bin/sh
# Rebuild from source without installing anything on the host.
set -eu
repo=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
engine=${CONTAINER_ENGINE:-podman}
output=${1:?Usage: build.sh NEW_OUTPUT_DIRECTORY}
if [ -e "$output" ]; then echo 'Choose a new output directory' >&2; exit 1; fi
mkdir -p "$output"
output=$(CDPATH= cd -- "$output" && pwd)
image=$($engine build -q -f "$repo/packaging/appimage/Containerfile" "$repo/packaging/appimage")
revision=$(git -C "$repo" rev-parse HEAD)
if [ -n "$(git -C "$repo" status --porcelain)" ]; then revision="$revision-dirty"; fi
epoch=$(git -C "$repo" show -s --format=%ct HEAD)
# No device, display, session-bus, home or container-engine socket mounts.
$engine run --rm --security-opt label=disable \
    -v "$repo:/src:ro" -v "$output:/output:rw" \
    -e JUHRADIAL_SOURCE_COMMIT="$revision" -e SOURCE_DATE_EPOCH="$epoch" "$image" sh /src/packaging/appimage/build-release.sh
