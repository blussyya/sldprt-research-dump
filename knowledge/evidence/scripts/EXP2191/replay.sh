#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); o=$(realpath "$3"); n=$(realpath "$4")
for h in 06b5063b557d1dc14eb37b2612087a33f0a69e2804c5a7cfff4be92d63a7eae3 30cc9242b4739e5b53676f3bf9cc63131b3de29ebb118f4678b77c24355d34ec 3a1007ea37bc19bec8a2398b83db204bc36db0c1687fba264160e898335c1ab2 77b81e1ca94b266e4c977bb3ec8fbb9cac294f394ff9d5a2b2b208fb401e0f1a ab35db15d337f808f9ce9ee8fc72cc243c2fb2d78d033cf8514ef96e0f65d399; do
 f=$o; [[ $h != 30cc* ]] || f=$n
 node "$d/read.cjs" "$r" "$s" "$f" "$h"
done | python3 -B "$d/check.py" "$s"
