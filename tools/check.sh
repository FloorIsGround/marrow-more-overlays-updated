#!/usr/bin/env bash
# Run from any directory with the target Blood and Marrow installations on PATH.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
bench=false
case "$*" in
    "") ;;
    --bench) bench=true ;;
    *) echo "usage: $0 [--bench]" >&2; exit 2 ;;
esac

runtime=$(dirname "$(dirname "$(realpath "$(command -v marrow)")")")
sdk=${MARROW_SDK:-$runtime/sdk}
export MARROW_SDK=$sdk
export BLOOD_CC=${BLOOD_CC:-$(command -v clang-blood)}
export LD_LIBRARY_PATH="$runtime/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
dll=${MARROW_DLL:-$runtime/lib/libmarrow.so}
test -r "$sdk/workspace.blood"
test -r "$dll"
blood --version
marrow --version

tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp/ws" build/packages
# Plain Blood needs the SDK package graph. Mount the mod in a private copy
# and keep all compiler stores, generated files and test data out of mod/.
cp -R "$sdk"/{packages,examples,kits,cli} "$tmp/ws/"
cp -R mod "$tmp/ws/"
sed '/members: \[/a\        "mod",' "$sdk/workspace.blood" > "$tmp/ws/workspace.blood"
sed 's@"marrow.blood"@"mod/marrow.blood"@' mod/package.blood > "$tmp/ws/mod/package.blood"
(
    cd "$tmp/ws"
    blood check moreoverlays --all-errors --db "$tmp/db"
    blood lint moreoverlays --db "$tmp/db"
    blood test moreoverlays --db "$tmp/db"
    blood test moreoverlays --db "$tmp/db" --seeds 256
    blood test moreoverlays --db "$tmp/db" --fuzz 512 -k 'scan windows'
    if "$bench"; then
        cp "$root/tests/benchmark.blood" mod/
        blood bench mod/benchmark.blood --db "$tmp/db" --samples 7 --warmup-ms 90 --min-ms 85
    fi
)

marrow check mod --sandbox --strict-wiring --blood --db "$tmp/check"
marrow test mod --sdk "$sdk" --db "$tmp/test"
python3 tools/controls.py
marrow check build/controls --strict-wiring --sandbox
marrow test build/controls --sdk "$sdk" --db "$tmp/mapped"
marrow pack mod --sdk "$sdk" --db "$tmp/pack" -o build/packages --json > build/pack.json
marrow fuse mod --compile --check-sides --sandbox --exclude-tests --sdk "$sdk" --db "$tmp/fuse" \
    --mc 26.4.1 -o build/moreoverlays.clot
marrow inspect build/moreoverlays.clot --json > build/inspect.json
python3 tools/verify_package.py
marrow fuzz --clot build/moreoverlays.clot --dll "$dll" --seed 391382 --runs 30 --steps 50 \
    --fault-rate 0.1 --out-repro build/fuzz --json > build/fuzz.json
python3 tests/scenarios.py build/scenarios
for case in render digits surfaces custom controls rebind remap biomes reload dimensions travel pair; do
    marrow e2e --scenario "build/scenarios/$case.json" --validate --strict-input --strict-logs > "$tmp/validation"
    head -n 1 "$tmp/validation"
done
