import { mainView } from "./scene.js";
import { getProjection } from "../data/projections.js";
import { RECENTER_PRESETS } from "../data/views.js";
import { clearSelection } from "./selection.js";
import { fitProjection } from "./projection.js";
import { lightOf } from "./geometry.js";
import { renderGlobeSphere, updateTerrainPaths } from "./render.js";
import { t } from "../i18n.js";
import { TIMING } from "../config.js";
import { emit, getState, setState } from "../state.js";
import { runExclusive } from "./busy.js";

// The active view, `recenter: { preset, rotate, tilt }` in the store:
// preset is the chosen view's id (null once the globe is dragged), rotate
// the rotation flat maps take, tilt the globe's full rotation. This module
// is its only writer; the globe drag goes through setViewRotation.
const DEFAULT_VIEW = { preset: "world", rotate: null, tilt: RECENTER_PRESETS[0].tilt };
setState({ recenter: DEFAULT_VIEW });

function patchView(patch) {
  setState({ recenter: { ...getState().recenter, ...patch } });
}

// A dragged globe no longer matches any preset.
export function setViewRotation(rotate, tilt) {
  patchView({ preset: null, rotate, tilt });
}

// The rotation the active view gives projDef — every render of the main
// map goes through this so the globe and the flat maps agree on the view.
export function rotationFor(projDef) {
  const { rotate, tilt } = getState().recenter;
  if (projDef.tilted) return tilt || rotate;
  return rotate;
}

// Spins the current projection's own sphere from the active rotation to the
// preset's, so recentering reads as a camera pan instead of a hard cut.
// Mirrors animateRotation's per-frame rotate() + repath loop, but against
// the live projection type instead of a fixed orthographic globe.
function animateRecenterRotation(view, projDef, fromRot, toRot, duration) {
  const from = fromRot || [0, 0, 0];
  const to   = toRot || [0, 0, 0];
  const projection = fitProjection(projDef, projDef.d3fn(), view.width, view.height);
  const pathFn      = d3.geoPath().projection(projection);
  const countries   = view.layers.countries.selectAll("path.country");

  return new Promise((resolve) => {
    const timer = d3.timer((elapsed) => {
      const t = d3.easeCubicInOut(Math.min(1, elapsed / duration));
      projection.rotate([
        from[0] + (to[0] - from[0]) * t,
        from[1] + (to[1] - from[1]) * t,
        (from[2] || 0) + ((to[2] || 0) - (from[2] || 0)) * t,
      ]);
      countries.attr("d", (d) => pathFn(lightOf(d)) || "");
      // Same per-frame refresh as animateBlend/animateRotation — terrain
      // (and the sphere outline/grid, if visible) used to only repaint at
      // the very end of a recenter, so they sat frozen throughout the
      // rotation while countries alone animated.
      renderGlobeSphere(view, projection);
      if (view.layers.terrain) updateTerrainPaths(view.layers.terrain, projection);
      emit("frame", { view, projection });
      if (elapsed >= duration) {
        timer.stop();
        resolve();
      }
    });
  });
}

export async function applyRecenter(presetId) {
  if (getState().busy || !getProjection(getState().projectionId).recenterable) return;

  emit("pointer:reset"); // a view change ends any pointer mode (flight path)

  const preset = RECENTER_PRESETS.find((p) => p.id === presetId);
  const currentDefForRot = getProjection(getState().projectionId);
  const fromRot = rotationFor(currentDefForRot);

  patchView({ preset: presetId }); // the button lights up before the animation

  clearSelection(); // mutually exclusive with the country-zoom selection, see note above

  const ran = await runExclusive(async () => {
    emit("view:changing");
    const currentDef = getProjection(getState().projectionId);
    const toRot = currentDef.tilted ? preset.tilt || preset.rotate : preset.rotate;
    await animateRecenterRotation(mainView, currentDef, fromRot, toRot, TIMING.recenterRotation);
    patchView({ rotate: preset.rotate, tilt: preset.tilt || null });
    mainView.setProjection(currentDef, rotationFor(currentDef)).render(); // final render with native clipping
  });
  if (!ran) return;
  emit("view:changed");
}

// A shared link opens on its view, without the sweep applyRecenter plays.
// Called after startOnProjection: like switchProjection, a projection that
// can't be recentred keeps the default view.
export function startOnView(presetId) {
  if (!getProjection(getState().projectionId).recenterable) return;
  const preset = RECENTER_PRESETS.find((p) => p.id === presetId);
  patchView({ preset: presetId, rotate: preset.rotate, tilt: preset.tilt || null });
}

export function resetRecenter() {
  setState({ recenter: DEFAULT_VIEW });
}
