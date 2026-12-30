#!/bin/bash
# Runs the C++ tests of mods/beastmaster in small slices, some side by side: bash scripts/test.sh [how many at once, 3]
# Built with: scripts\dev.cmd cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release, then scripts\dev.cmd cmake --build build
cd "$(dirname "$0")/.." || exit 1
E=./build/beastmaster_tests.exe; j=${1:-3}; k=$((j * 6)); logs=build/test_logs
[ -x "$E" ] || { echo "no $E: build it first"; exit 1; }
rm -rf "$logs"; mkdir -p "$logs"
n=$($E -c | grep -oE '[0-9]+' | tail -1); s=$(( (n + k - 1) / k ))
[ "${n:-0}" -gt 1 ] || { echo "no tests found"; exit 1; }
seq 1 "$k" | xargs -P "$j" -I{} bash -c '"$0" -f=$(( ({}-1)*$1 + 1 )) -l=$(( {}*$1 )) > "$2/{}.txt" 2>&1' "$E" "$s" "$logs"
grep -hE 'ERROR|values:|logged:' "$logs"/*.txt | cut -c1-230
ok=$(grep -l 'Status: SUCCESS' "$logs"/*.txt | wc -l)
echo "$n tests, slices ok: $ok of $k"
[ "$ok" -eq "$k" ]
