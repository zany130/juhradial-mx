#!/bin/sh
# Run inside the pinned build container; /src is read-only and /output is new.
set -eu
export LC_ALL=C TZ=UTC
: "${SOURCE_DATE_EPOCH:?Set SOURCE_DATE_EPOCH to the source commit timestamp}"
mkdir -p /build/source /build/cargo /build/python-packages
cp -a /src/. /build/source/
cd /build/source
export CARGO_TARGET_DIR=/build/target
cargo build --release --locked --manifest-path daemon/Cargo.toml
# Distribution-signed Python packages eliminate pip/build-backend downloads.
cp -a /usr/lib/python3/dist-packages/. /build/python-packages/
python3 packaging/appimage/build-appdir.py --layout debian --python-version 3.11 \
    --runtime /usr --python-packages /build/python-packages \
    --daemon /build/target/release/juhradiald --patchelf /usr/bin/patchelf \
    --appdir /build/JuhRadialMX.AppDir
app=/build/JuhRadialMX.AppDir
cp /opt/debian-packages.lock "$app/usr/share/juhradial/"
cp /opt/build-inputs.json "$app/usr/share/juhradial/"
cp -a /usr/share/common-licenses "$app/usr/share/licenses/debian-common"
cp /opt/ydotool-src/LICENSE "$app/usr/share/licenses/ydotool-LICENSE"
python3 packaging/appimage/check-abi.py "$app" --max-glibc 2.36
# Diagnostic commands never claim the desktop bus or open hardware.
mkdir -p /build/runtime
chmod 700 /build/runtime
export XDG_RUNTIME_DIR=/build/runtime QT_QPA_PLATFORM=offscreen HOME=/build/test-home
mkdir -p "$HOME"
"$app/AppRun" --python -c 'import PyQt6.QtCore, PyQt6.QtSvg, PyQt6.QtQml, gi, cryptography, requests, zeroconf'
"$app/AppRun" --python "$app/usr/share/juhradial/settings-qt/bridge/compat.py"
"$app/AppRun" --python -c 'import sys; sys.path.insert(0, "/build/JuhRadialMX.AppDir/usr/share/juhradial"); from flow.keys import generate_identity; from flow.crypto import generate_x25519_keypair; from flow.marconi import derive_marconi_key; key, public, node = generate_identity(); assert generate_identity()[1] == public; peer, peer_public = generate_x25519_keypair(); assert len(derive_marconi_key(key, peer_public)) == 32'
"$app/AppRun" --python -m pytest -q /build/source/overlay/flow/test_marconi.py /build/source/overlay/flow/test_juhflow_bridge.py
desktop-file-validate "$app/juhradial-mx.desktop"
"$app/usr/bin/juhradiald" --version
find "$app" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
mkdir -p /output
ARCH=x86_64 /opt/squashfs-root/AppRun --runtime-file /opt/inputs/runtime "$app" /output/JuhRadialMX-x86_64.AppImage
(cd /output && sha256sum JuhRadialMX-x86_64.AppImage > SHA256SUMS)
cp /opt/debian-packages.lock /opt/build-inputs.json /output/
