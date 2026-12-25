---
name: freecad-joint-clearance
description: Measure how far a moving part can travel in FreeCAD through the FreeCAD MCP tools, find what collides first, and compare designs. Use for hinges, pivots, ball joints, sliders and lids - clearance, range-of-motion and before/after motion checks.
---

# FreeCAD joint and motion clearance

Give a defensible motion estimate without confusing a CAD obstruction with
usable movement in the made part.

## Define the motion

- Identify the moving and fixed parts. Parts that move together are one
  moving group.
- Take the pivot or direction from the geometry, never from a bounding box:

  | Joint                | Where the motion comes from                                            |
  | -------------------- | ---------------------------------------------------------------------- |
  | Hinge, pin, shaft    | Axis of the pin or bore: cylinder faces in `get_shape_geometry`        |
  | Ball and socket      | Sphere centre from `find_sphere_centres`; one axis per motion measured |
  | Slider, drawer, plug | Direction of the guiding faces or edges in `get_shape_geometry`        |

- State the axis or direction, frame and sign for each motion, and the
  neutral pose you start from. Ask only if the model can't tell you.
- Note intended contact, such as a press fit, a snap or a gripped ball. It
  overlaps at rest on purpose and is not a collision.

## Measure

- **Rotation:** `sweep_clash` for each axis, over a range wide enough to
  find a limit in both directions. Choose the step from the smallest feature
  that could be stepped over, and the precision from the question.
- **Sliding:** `check_overlap` with an `offset` in `pose_a`, at even steps,
  then halve the interval around the first clash.
- **Combined motion:** `check_overlap` with `pose_a` and `pose_b`.
  Single-axis limits don't define a safe region; test the combinations that
  matter.
- Excluding a pair hides every stop between those parts, including a real
  one. Prefer allowing the overlap present at rest, and give a reason for
  any exclusion.
- When comparing designs, repeat exactly the same test on each.
- If these tools are missing, report the gap. Don't build temporary booleans
  in the user's document instead.

## Interpret

- Zero overlap doesn't prove clearance: report the gap at the last clear
  position, and "touching" as contact.
- The overlap threshold filters numerical noise. It is not a manufacturing
  allowance; state any allowance separately.
- Stepped tests bracket the limit; report the bracket (last clear, first
  clash), not an exact value.
- Name the limiting pair and contact region from the result, rather than
  assuming it from the shape of the parts.

## Report

Keep a short table for the user, and include:

- Design revision and object names; moving and fixed parts.
- Pivot or direction (mm), frame, sign convention, neutral pose, and the
  order of combined motions.
- Intended contact allowed or excluded, and why.
- Step, precision and threshold used.
- Per direction: last clear and first clash position, limiting pair, contact
  region, gap at the last clear position.
- Differences from the baseline design.
- Which statements come from CAD and which from the user's made parts. CAD
  has no tolerance, friction or flex.

Change the design only within the scope the user gave. A request to measure
clearance is not a request to remove the obstruction.
