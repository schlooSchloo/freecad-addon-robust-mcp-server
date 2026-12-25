---
name: freecad-print-preparation
description: Prepare FreeCAD parts for FDM printing through the FreeCAD MCP tools - orientation, bed contact, overhangs, wall thickness, fits, meshes and export checks. Use for print preparation and deliverable checks, not for operating a printer.
---

# FreeCAD print preparation

Prepare the requested part and files for FDM printing, keeping model
evidence separate from physical print results.

## Establish the print intent

- Read the project's settings: material, nozzle, layer height, supports,
  finish, orientation and protected interfaces. Ask only for what changes
  the decision.
- An export or printability request is not a request to redesign a joint or
  add supports. Report problems and keep geometry changes within scope.
- The numbers below are common starting points, not limits. The project's
  settings and the user's own test prints come first.

## Orientation and bed contact

- Orient a separate print copy, so the assembly keeps its pose. Put the
  chosen face down and its lowest point at Z = 0; check the bounds.
- Keep three contact measures apart, and say which you used:
  - flat bed-contact area: faces on the build plane (`get_shape_geometry`);
  - first-layer section: `get_section_outline` one layer height above the bed;
  - slicer contact: paths, supports and brim, which only the slicer knows.
- Compare candidates with the same measure. Area alone doesn't decide it:
  also weigh continuity of contact, height, overhangs, visible faces, and
  strength. Layers separate more easily than they break, so avoid loads that
  pull them apart.

## Overhangs and thin features

- **Overhangs:** faces leaning more than about 45° from vertical usually need
  support. Find downward-facing faces from their normals in
  `get_shape_geometry`. For curved faces compare sections a few layers apart:
  the outline should not grow outwards by more than about one layer height
  per layer.
- **Bridges and holes:** flat undersides need support at both ends.
  Horizontal holes sag at the top; a teardrop or flat top avoids support.
- **Walls:** aim for at least two nozzle widths (0.8 mm for a 0.4 mm nozzle),
  and more where the part carries load. Measure the thinnest places in
  sections, not just the nominal thickness.
- **Small details:** raised or engraved features narrower than one nozzle
  width may vanish. Pins and posts need more than the wall minimum.

## Fits and protected interfaces

- Parts modelled at the same size won't fit when printed. As a starting
  gap per side, 0.1 to 0.2 mm is a tight fit and 0.2 to 0.4 mm a sliding
  one. Small holes tend to print undersized. Suggest a small test piece
  before a long print.
- State the gap you measured in CAD separately from the allowance you
  recommend.
- **Scaling:** scaling a part scales its joints, holes and threads too. When
  it must still fit an unscaled part, keep the interface at its original
  size, reposition it on the scaled part, and check it in every variant.

## Meshes and export

- Make meshes with `create_mesh_from_shape`. Choose a deflection well below
  the layer height and the smallest curve that matters. Meshes are static
  snapshots: regenerate after edits.
- Check every mesh with `check_mesh`: components, open and non-manifold
  edges, winding and volume. A successful export or import doesn't prove a
  mesh is watertight. Intentional separate parts are fine; say so.
- **Export the mesh you checked**, by naming the mesh object in
  `object_names`. Naming the original part makes a new mesh at
  `mesh_tolerance` instead. Compare `facet_count` with the checked mesh.
- STL has no units: check the dimensions in mm. A pre-scaled file should be
  imported at 100%; say so to the recipient.
- File exports may need the user's approval in FreeCAD.
- After saving into a new folder, check linked files with
  `get_document_dependencies`.

## Report

Name the candidates, orientation, files, and the checks actually run. Record
print feedback against the exact candidate printed, and keep unreported
outcomes unknown. Put printer- and project-specific lessons in the project
profile, not in this skill.
