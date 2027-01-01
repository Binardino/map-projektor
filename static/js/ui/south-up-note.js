import { subscribe } from "../state.js";

// ============================================================
// SOUTH-UP NOTE
//
// Visitors took the Brazil view for a bug, and its explanation was only a
// tooltip, which a phone never shows. The note follows the map, not the
// button: a dragged globe no longer counts as the Brazil view but still has
// south at the top, which is the moment the explanation is needed.
// ============================================================
const noteEl = document.getElementById("south-up-note");

const isSouthUp = ({ recenter }) => recenter?.rotate?.[2] === 180;

// Only when the map turns over: the slice also changes on every frame of a
// drag, which would bring a closed note back.
subscribe(["recenter"], (state, previous) => {
  if (isSouthUp(state) !== isSouthUp(previous)) noteEl.hidden = !isSouthUp(state);
});

document.getElementById("south-up-note-close").addEventListener("click", () => { noteEl.hidden = true; });
