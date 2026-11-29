#!/bin/bash
# Static + signature checks for the RC-Astro PI module on macOS.
# Usage: bash check.sh [path-to.dylib]
set -u
DYLIB="${1:-payload/RCAstroSuite-pxm.dylib}"

echo "===== host ====="
uname -a
echo "arch: $(uname -m)"
sw_vers 2>/dev/null || true

echo
echo "===== file type ====="
file "$DYLIB"

echo
echo "===== architectures ====="
lipo -archs "$DYLIB" 2>/dev/null || echo "(lipo failed)"
lipo -detailed_info "$DYLIB" 2>/dev/null | sed -n '1,40p'

echo
echo "===== code signature (info) ====="
codesign -dv --verbose=4 "$DYLIB" 2>&1 | sed -n '1,30p'

echo
echo "===== code signature (verify) ====="
codesign --verify --deep --strict --verbose=2 "$DYLIB" 2>&1 | sed -n '1,20p'
echo "verify exit: $?"

echo
echo "===== Gatekeeper assessment ====="
spctl -a -vv "$DYLIB" 2>&1 | sed -n '1,10p'

echo
echo "===== linked libraries ====="
otool -L "$DYLIB" 2>/dev/null | sed -n '1,30p'

echo
echo "===== load commands of interest ====="
otool -l "$DYLIB" 2>/dev/null | grep -E "LC_CODE_SIGNATURE|LC_SEGMENT_64|segname|sectname|LC_BUILD_VERSION|platform" | sed -n '1,60p'

echo
echo "===== hashes ====="
shasum -a 256 "$DYLIB"
echo "done."
