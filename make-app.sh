#!/bin/sh
# Builds Cold Slab.app: ./make-app.sh [folder] [universal]. Run it on a Mac with Blood 0.0.27 on the PATH.
# Run the universal build on an Intel Mac: the Intel half is a plain build for this machine.
set -eu
cd "$(dirname "$0")"
out=${1:-build}
mkdir -p "$out"
app="$out/Cold Slab.app/Contents"
mkdir -p "$app/MacOS" "$app/Resources/art/fonts"
if [ "${2:-}" = universal ]; then
    blood build cold_slab.app.main --target macos-arm64 -o "$out/arm64"
    blood build cold_slab.app.main -o "$out/x86_64"
    lipo -create "$out/arm64" "$out/x86_64" -output "$app/MacOS/cold-slab"
else
    blood build cold_slab.app.main -o "$app/MacOS/cold-slab"
fi
cp art/*.png "$app/Resources/art/"
rm -f "$app/Resources/art/icon.png"
set="$out/icon.iconset"
mkdir -p "$set"
for n in 16 32 128 256 512; do
    sips -z $n $n art/icon.png --out "$set/icon_${n}x${n}.png" >/dev/null
    sips -z $((n * 2)) $((n * 2)) art/icon.png --out "$set/icon_${n}x${n}@2x.png" >/dev/null
done
iconutil -c icns "$set" -o "$app/Resources/icon.icns"
cp LICENSE THIRD_PARTY.md "$app/Resources/"
cp art/fonts/Alegreya.ttf art/fonts/AlegreyaSans-Regular.ttf art/fonts/AlegreyaSans-Medium.ttf art/fonts/OFL.txt "$app/Resources/art/fonts/"
cat > "$app/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Cold Slab</string>
<key>CFBundleDisplayName</key><string>Cold Slab</string>
<key>CFBundleIdentifier</key><string>io.github.rajprasad19.cold-slab</string>
<key>CFBundleExecutable</key><string>cold-slab</string>
<key>CFBundleIconFile</key><string>icon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>0.1.0</string>
<key>CFBundleVersion</key><string>1</string>
<key>LSMinimumSystemVersion</key><string>15.0</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
P
codesign --force --sign - "$out/Cold Slab.app"
echo "Built $out/Cold Slab.app"
