# Unified 3D Curve preview — December 7, 2026

The owner expanded the initial Through Points proposal into one tool with three
radio methods, in this order: Through Points, From Two Sketches, Sketch + Depth.
All methods offer Straight segments or Smooth curve. The first default result is
3D Curve001. The owner answered **“Approve the updated panel”** to the explicit
three-screenshot approval question in this chat before functional integration.

- [Through Points](panel.png)
- [From Two Sketches](two-sketches.png)
- [Sketch + Depth](depth.png)
- [Straight point curve](straight.png)
- [Straight two-sketch curve](two-straight.png)
- [Straight sketch/depth curve](depth-straight.png)
- [Linked depth point](depth-linked.png)

These images are presentation prototypes using actual shared native Qt controls;
they are not installed working-feature evidence. Method switching and visibility
were checked, along with the original point-editor cases. The JSON receipt and
candidate source are retained. Geometry/picking/persistence callbacks remain
stubbed in this prototype. Source sketch names and numbers are illustrative.

Companion session `5a4edd267006`, exact allowlist `curve_panel.py`, captured
fingerprint `f885ad23a9f3539942d13fd146ce174655e672eeca13a210b9b61cb6c89de055`.
The companion approval field was never changed: owner-authorized direct chat
approval of screenshots is the controlling approval record. The earlier
Through Points preview remains historical evidence, not the current interface.

The initial prototype describes smoothing within tolerance. The first functional
increment preserves smooth native sketch geometry and rejects hard corners that
would require changing sketch intent; it does not invent unrestricted corner
rounding. Straight output enforces its approximation tolerance. See the
[implementation record](../curve3d-implementation-20261207/README.md).
