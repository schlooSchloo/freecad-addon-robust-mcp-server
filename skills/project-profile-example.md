# Project profile: articulated figures (example)

A project profile holds what is true for one project or printer, so the
skills stay general. Copy this file into the project's own folder, change the
values, and point Claude at it. This example keeps the ball-joint notes that
used to be in the print preparation skill.

## Settings

- **Meshes:** 0.01 mm linear deflection suits small figure parts.
- **Motion checks:** 5° steps refined to 0.5° suit most figure joints.
- **Protected interfaces:** ball joints and their sockets, stand sockets.

## Ball joints with a flat cut

- A sphere of radius R cut flat at distance d from its centre (0 ≤ d < R)
  leaves a flat of area π(R² − d²) and a height of R + d along the cut's
  normal.
- When scaling a part that must still fit the same socket or stand, keep R
  and d fixed. Scale the part and the cut plane, then place the sphere
  centre at p − d·n (p on the scaled plane, n its outward normal).
- For a plain `Part::Sphere` with local Z along n: Angle1 = −90°,
  Angle3 = 360°, Angle2 = asin(d / R).
- Check R, d and the cap plane in every variant and in the exported meshes.
