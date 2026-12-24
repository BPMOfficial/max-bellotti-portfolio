#!/bin/sh
# finish.sh raw.glb out.glb  -- thins the baked keys, quantises, compresses (EXT_meshopt_compression)
set -e
G=${GLTF_TRANSFORM:-"npx @gltf-transform/cli"}
D=$(mktemp -d)
$G dedup "$1" "$D/a.glb" && $G resample "$D/a.glb" "$D/b.glb" --tolerance 0.0002 && $G prune "$D/b.glb" "$D/c.glb" --keep-attributes true --keep-leaves true && $G meshopt "$D/c.glb" "$2" --level medium
rm -r "$D"
ls -la "$2"
