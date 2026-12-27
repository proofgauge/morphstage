#!/bin/sh
set -eu
mkdir -p work
repo=https://github.com/proofgauge/morphstage.git
copy_ref() {
    path="work/$1"
    hash="$2"
    if [ ! -e "$path" ]; then
        mkdir "$path"
        git init -q "$path"
        git -C "$path" fetch --quiet --depth 1 "$repo" "$hash"
        git -C "$path" checkout -q --detach FETCH_HEAD
    fi
    test "$(git -C "$path" rev-parse HEAD)" = "$hash"
}
copy_ref head f6c1e80836297923b591e5c9febbf2eb4755e185
copy_ref body 04c5d26de57578b9077f57c6d362dd9416c1d42d
make -C work/body libsurface.so
make
