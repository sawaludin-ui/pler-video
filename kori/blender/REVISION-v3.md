# Kori v3 — revision notes

## Delivered
- Editable model: [kori-v3.blend](<kori-v3.blend>).
- Embedded-texture GLB: [kori-blender-v3.glb](<../kori-blender-v3.glb>).
- Interactive viewer: [kori-3d.html](<../kori-3d.html>).
- [Concept / old model / revision](<../kori-v3-comparison.png>).

## Fixes
Shortened and rounded fringe; raised half-lidded iris position; surface-following upper lids; adjusted headphone band; rebuilt garment, longer trouser legs, curved sleeves and fused hands; corrected waist bulge; replaced flat candy target with spherical seam. Viewer now loads the actual Blender GLB rather than a different procedural model.

## Verification
Blender 4.5.17 LTS rendered front, close-up, three-quarter, side and back. GLB contains 61 mesh nodes, 16 materials and one embedded image. Structure checks passed five consecutive runs. Chrome loaded the GLB and four angle buttons plus auto-rotation worked without JavaScript exceptions.

## Remaining visual differences
This is a revised approximation, not an exact reconstruction: hair grouping, facial volume, shoe shape and cloth folds still differ from the concept. The model is a static pose with no rig, blendshape expressions or lip-sync. Old procedural animation viewer is preserved separately.

## Blender connection
The installed Blender MCP addon listens on loopback 127.0.0.1:9876. Commands were verified over its local JSON socket and the revised scene was opened through it. This is not a registered native MCP tool transport in DSH. Original source and the unsaved GUI scene were preserved before opening v3.

## Rebuild
Run Blender in a separate background process with --factory-startup --python kori_v3.py, then --python finalize_v3.py. The scripts currently use this project location on D:.
