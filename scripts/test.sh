#!/bin/bash
# Runs the C++ tests of mods/beastmaster in even slices side by side: bash scripts/test.sh [slices, 3]
# Built with: scripts\dev.cmd cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release, then scripts\dev.cmd cmake --build build
cd "$(dirname "$0")/.." || exit 1
E=./build/beastmaster_tests.exe; k=${1:-3}; logs=build/test_logs
[ -x "$E" ] || { echo "no $E: build it first"; exit 1; }
rm -rf "$logs"; mkdir -p "$logs"
n=$($E -c | grep -oE '[0-9]+' | tail -1); s=$(( (n + k - 1) / k ))
[ "${n:-0}" -gt 1 ] || { echo "no tests found"; exit 1; }
for i in $(seq 1 "$k"); do "$E" -f=$(( (i-1)*s + 1 )) -l=$(( i*s )) > "$logs/$i.txt" 2>&1 & done; wait
grep -hE 'ERROR|values:|logged:' "$logs"/*.txt | cut -c1-230
ok=$(grep -l 'Status: SUCCESS' "$logs"/*.txt | wc -l)
echo "$n tests, slices ok: $ok of $k"
[ "$ok" -eq "$k" ]
