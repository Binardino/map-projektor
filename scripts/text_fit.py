"""Checks that every text fits its box, in every language.

Translations run longer or taller than the English they replace, so this walks
the languages on a desktop and a phone window, upright and on its side: no text may overflow its button,
and the cards and tour bubbles must stay inside the window. A text box that
scrolls is allowed (nothing is cut off) but listed, so it can be looked at.

Usage:
    poetry run python scripts/text_fit.py
"""
import re
import sys

from playwright.sync_api import sync_playwright

from perf_transitions import BASE_URL, ROOT_DIR, skip_tour, start_server, stop_server

VIEWPORTS = {
    "desktop": {"width": 1280, "height": 800},
    "phone": {"width": 390, "height": 740},
    "phone on its side": {"width": 568, "height": 320},
}
LANGUAGES = re.findall(r'\{ code: "([\w-]+)", name:', (ROOT_DIR / "static" / "js" / "i18n.js").read_text(encoding="utf-8"))

# Runs in the page. The tour's steps and the projection cards are filled
# directly: playing them for real means a morph per step, per language.
MEASURE_JS = """async () => {
  const hard = [], scrolls = [];
  const box = (el) => el.getBoundingClientRect();
  const inWindow = (r) => r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1;
  const messages = await (await fetch(`/static/i18n/${document.documentElement.lang}.json`)).json()
    .catch(() => ({}));
  const text = (key, fallback) => messages[key] ?? fallback;

  const modal = document.getElementById("help-modal");
  if (!inWindow(box(modal))) hard.push("welcome modal outside the window");
  if (modal.scrollHeight > modal.clientHeight + 1) scrolls.push("welcome modal");
  document.getElementById("help-modal-close").click();

  document.querySelectorAll(".proj-btn, .recenter-btn").forEach((el) => {
    if (el.scrollWidth > el.clientWidth + 1) hard.push(`button text too wide: ${el.textContent.trim()}`);
  });

  document.getElementById("language-toggle-btn").click();
  const languageCard = document.getElementById("language-card");
  if (!inWindow(box(languageCard))) hard.push("language card outside the window");
  document.querySelectorAll(".language-option").forEach((el) => {
    if (el.scrollWidth > el.clientWidth + 1) hard.push(`language name too wide: ${el.textContent}`);
  });
  document.getElementById("language-card-close").click();

  document.getElementById("compare-toggle-btn").click();
  if (!inWindow(box(document.getElementById("compare-card")))) hard.push("compare card outside the window");
  document.getElementById("compare-toggle-btn").click();

  // The south-up note comes uninvited: besides fitting, it must leave every
  // control around it reachable.
  const note = document.getElementById("south-up-note");
  note.hidden = false;
  const noteBox = box(note);
  if (!inWindow(noteBox)) hard.push("south-up note outside the window");
  if (note.scrollWidth > note.clientWidth + 1) hard.push("south-up note text too wide");
  if (note.scrollHeight > note.clientHeight + 1) scrolls.push("south-up note");
  for (const id of ["sidebar-toggle", "zoom-controls", "map-tools", "map-credit", "info-panel"]) {
    const other = box(document.getElementById(id));
    const apart = noteBox.right <= other.left || other.right <= noteBox.left || noteBox.bottom <= other.top || other.bottom <= noteBox.top;
    if (other.width && !apart) hard.push(`south-up note covers #${id}`);
  }
  note.hidden = true;

  // The info panel, unfolded. Its columns may scroll on a short screen by
  // design; what must hold is the panel inside the window, its header on one
  // row of controls and the toolbar still whole above it.
  document.getElementById("info-panel-toggle").click();
  const panel = document.getElementById("info-panel");
  const header = panel.querySelector(".info-panel-header");
  const content = document.getElementById("info-panel-content");
  if (box(document.getElementById("map-tools")).bottom > box(document.getElementById("map-container")).bottom + 1) {
    hard.push("info panel cuts the toolbar");
  }
  const fields = ["origin", "preserves", "distorts", "bestFor"];
  for (const p of window.__app.PROJECTIONS) {
    document.getElementById("info-panel-name").textContent = text(`projection.${p.id}.name`, p.id);
    const cells = content.querySelectorAll("dd");
    fields.forEach((field, i) => { cells[i].textContent = text(`projection.${p.id}.${field}`, cells[i].textContent); });
    if (!inWindow(box(panel))) hard.push(`info panel outside the window: ${p.id}`);
    if (header.scrollWidth > header.clientWidth + 1) hard.push(`info panel header too wide: ${p.id}`);
    if (content.scrollHeight > content.clientHeight + 1) scrolls.push(`info panel: ${p.id}`);
  }
  document.getElementById("info-panel-toggle").click();

  const tour = document.getElementById("tour");
  const bubble = document.getElementById("tour-bubble");
  tour.hidden = false;
  for (const step of ["mercator", "equalEarth", "views", "tools", "infoPanel", "language", "navigation"]) {
    document.getElementById("tour-title").textContent = text(`tour.step.${step}.title`, "");
    document.getElementById("tour-text").textContent = text(`tour.step.${step}.text`, "");
    if (bubble.offsetHeight > innerHeight - 24) hard.push(`tour bubble taller than the window: ${step}`);
  }
  tour.hidden = true;
  return { hard, scrolls };
}"""


def main():
    failures = []
    server = start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for lang in LANGUAGES:
                for name, viewport in VIEWPORTS.items():
                    page = browser.new_page(viewport=viewport)
                    skip_tour(page)
                    page.add_init_script(f"localStorage.setItem('mapProjektorLanguage', '{lang}')")
                    page.goto(BASE_URL)
                    page.wait_for_selector("path.country")
                    page.evaluate("() => document.fonts.ready")
                    result = page.evaluate(MEASURE_JS)
                    status = "ok" if not result["hard"] else "FAIL"
                    note = f"  scrolls: {', '.join(result['scrolls'])}" if result["scrolls"] else ""
                    print(f"  {status:5s} {lang:3s} {name}{note}")
                    failures += [f"{lang} {name}: {problem}" for problem in result["hard"]]
                    page.close()
            browser.close()
    finally:
        stop_server(server)

    if failures:
        print("\nTEXTS THAT DO NOT FIT:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print(f"\nEvery text fits, in {len(LANGUAGES)} languages.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
