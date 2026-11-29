# Kori — reference analysis before v4

Primary design: ../../kori-hero.jpg (896x1200). Turnarounds support volume, but are not pixel-identical designs: frontal turnaround has a longer central bang, changed ear cushions and arm pose. Hero image wins conflicts. Orange character examples specify finish quality only.

## Camera and landmarks (initial manual readings, pixels)
- Near frontal, long lens; slight view downward onto shoes, almost level at eyes.
- Hair crown (448,120); headset top (448,108).
- Outer hair x230..670; front fringe tips vary y375..402.
- Eyelids left x307..398 and right x498..590 at y418; eyes bottom around y460.
- Cheeks x280..617 around y480; chin y565; nose tip approximately (451,475).
- Headphone outside x194..702, earcup y374..517.
- Candy center (444,530), radius25. Raised palm approximately (384,615).
- Jacket hem y876; toe/sole bottom y1127.

## Gaps in v3
Crown too high; hair too wide; bangs overlap uniformly and obscure sculpted sweep; no distinct winding central lock. Headset appears separated from head by a thick dark cushion, wrong side silhouette. Facial texture is mapped through distorted sphere coordinates, shrinking eye vertical size and producing pale flat eyes. Chin is planar/pointed without soft cheeks, nose lacks silhouette. Hand grip too small and high. Body too narrow; shoes box-shaped.

## Plan
Match camera to a pixel-to-world plane first and lock it. Replace only hair region in a copy of existing v3 scene with individually shaped, tapered sculpted clumps following traced hero curves (not radial clones). Render/overlay. Then fit headphone. Then rebuild surface-conforming eyes and sculpt face; no fake percentage rating. Preserve all previous source files and stable viewer until the head passes comparison.

## Art direction
Vinyl/PVC sculpture, not strand-based realistic hair. Platinum ivory hair satin, warm skin with subtle blush, muted blue-gray irises, white headset with small teal dot, black open jacket, gray hoodie. Soft large upper-left key, controlled frontal fill, narrow red rim. No emissive skin or overexposed material.

## Skills used
https://github.com/arjun988/blender-skills
Reference-image-match, visual-match-checklist, hair-groom (flow/clump/silhouette principles), character-artist, lookdev. Repo is guidance, not a geometry generator.
