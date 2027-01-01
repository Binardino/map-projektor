# Changelog

All notable changes to this project are documented here, grouped by sprint/session. Format loosely follows [Keep a Changelog](https://keepachangelog.com/).

## 2027-01-01 — A note explains the south-up map (on `feat/south-up-note`)

### Added
- "Why is south at the top?": a small note on the map, in the 18 languages, whenever south is at the top, shared links included. Visitors took the Brazil-centred view for a bug, and its explanation was only a tooltip, which a phone never shows. It stays while the globe is dragged, goes with ✕ or with the view, and comes back the next time the view is chosen

### Fixed
- The explanation, in every language: IBGE is Brazil's national institute of geography and statistics, not its mapping institute, and the text no longer implies that there are only two ways up for a map. It now opens by saying that the view is a choice, not a mistake

### Tests
- A smoke scenario for the note, and `scripts/text_fit.py` checks that it fits and covers no control, in every language and window

## 2027-01-01 — The Brazil view turns the map (on `fix/brazil-view-rotation`)

### Fixed
- The Brazil-centred view put south at the top with a vertical mirror: Africa stayed on the right of Brazil and every coastline was back to front. The map is now turned by 180°, with east on the left, as on the IBGE and McArthur maps the view cites. Going to this view and back, the globe tips over instead of folding flat
- On the globe, dragging in this view turned the map against the pointer. It now follows it, and south stays at the top, on a flat map chosen afterwards too

### Changed
- The half turn is part of the view's rotation, so the mirror's own state, animation and resize code are gone
- `scripts/e2e_smoke.py` checks where Brazil, Argentina and Nigeria sit on screen in this view, on every projection that takes a view, and that the globe follows a drag in the four directions

## 2026-11-18 — Review fixes for the faceted globe (on `fix/dymaxion-facet-review`)

### Fixed
- The 150 ms swap between the true globe and the facet globe let a quarter of the backdrop show through midway, since both layers faded against each other (their coverage is 1 − (1 − a)(1 − b), 75% at the middle). Only the layer on top fades now, over a globe that stays whole underneath
- A polyhedral route that threw midway (the map image failing to decode) left its net or canvas over the next projection, and on the way out the map hidden. The route now removes whatever it mounted and restores the map in a `finally`
- On the way out the facets are mounted before the map underneath is hidden, so decoding their image no longer leaves only the net on screen
- The comments describing the route and `buildNet` mention the facet stage

### Tests
- Two smoke scenarios, each shown to fail on the previous code: the route leaves no trace after a forced decode failure (both directions), and the swap's coverage never falls under 0.99

## 2026-11-18 — Dymaxion: the globe facets into the icosahedron (on `feat/dymaxion-facet-globe`)

### Changed
- Going to Dymaxion, the round globe no longer fades into the closed icosahedron: it is cut into 36 facets per face, and each one travels from the sphere to its place on the solid, so the globe visibly turns into the hexagonal shape before it turns and unfolds as before. Switching away plays the same film backwards. The facets are drawn on a canvas, hiding the ones that turn their back to the viewer, and carry the map's own picture; at the end they stand exactly where the net starts, so the hand-over does not jump
- A 150 ms crossfade joins the true globe to the facet globe (and back): they are not the same picture, 8% of the pixels differ at the swap, a cut would show. `TIMING.polyhedralFade` is replaced by `polyhedralFacet` (700 ms) and `polyhedralSwap` (150 ms)
- `core/polyhedral-unfold.js` gains `subdivideTriangle` and `facetFrame(u)`, with unit tests and a smoke check that the facets meet the closed solid at `u = 1` and lie on the globe at `u = 0`

## 2026-11-18 — "Spilhaus (oceans)" (on `feat/spilhaus-oceans`)

### Changed
- Spilhaus' label says what it shows, "Spilhaus (oceans)", in every language, so the map of the world as a fish would see it can be found in the list

## 2026-11-18 — Dymaxion unfolds out of the globe (on `feat/dymaxion-unfold`)

### Changed
- Switching to Dymaxion no longer crossfades: the map folds onto the globe, which gives way to the icosahedron sitting exactly on it (its 12 vertices on theirs); the solid turns to face you, then opens hinge by hinge, from the middle out, into Fuller's flat map. Switching away plays the same film backwards. The map is painted once and cut into its 24 faces, which are only moved in 3D, so the animation stays smooth although drawing Dymaxion takes about 250 ms
- The registry's `transition: "unfold"` replaces `"fade"`; the crossfade, which nothing else used, is gone. `core/polyhedral-unfold.js` holds the folding maths, with its unit tests
- The perf harness records each transition until it has really ended, since this route outlasts the polar one its window was sized on

## 2026-11-17 — The info bar peeks in the tour (on `feat/onboarding-peek`)

### Changed
- In the onboarding tour, the bottom info bar no longer just bounces: it rises far enough to show a column's title and two lines of text, holds, then folds back, so it reads as a sheet with more under it. It slides over the map, which keeps its size; the tour's frame and bubble make room for the rise. Nothing moves when the system asks for reduced motion, and an open panel is left as is
- `scripts/e2e_smoke.py` checks that the columns show, the bubble stays clear, the map keeps its size and the bar stays folded

## 2026-11-17 — Dymaxion (on `feat/dymaxion`)

### Added
- A 20th projection in a new "Polyhedral" family: Buckminster Fuller's Dymaxion map (1954), the Earth on an unfolded icosahedron, cut through the oceans so the land reads as one island. In every language, with its "Did you know?" and its Wikipedia link. `d3-geo-polygon` 2.0.1 is loaded for it
- A crossfade for a map no blend can follow (`transition: "fade"` in the registry): the map on screen is frozen as a copy, the target is drawn underneath, then one fades into the other, overlays included. `scripts/e2e_smoke.py` checks it leaves nothing behind

### Known limitations
- Drawing Dymaxion takes about 250 ms: switching to it pauses a quarter of a second before the fade, and resizing the window on it redraws in about 0.7 s with every overlay on

## 2026-11-17 — Peirce quincuncial (on `feat/peirce`)

### Added
- A 19th projection in the "Square" family: Peirce's quincuncial (1879), the North Pole in the middle of a square and the southern hemisphere split between its four corners. The globe turns to its aspect and unfolds into it, as for Spilhaus. In every language, with its "Did you know?" and its Wikipedia link

### Fixed
- The globe unfolds into a projection cutting the way that projection does: Peirce and the polar views clip with a circle only, and the antimeridian cut the unfold added left a stray edge in Peirce's corner and a tick across the polar views' Antarctic ring until the morph ended

## 2026-11-17 — Wikipedia link in the info panel (on `feat/wikipedia-link`, issue #68)

### Added
- A book beside the projection's name in the info panel opens its Wikipedia article in a new tab, in the interface language where the article exists and in English otherwise. A drawn book rather than Wikipedia's logo, which is a Wikimedia trademark
- `scripts/fetch_wikipedia_links.py` reads which articles exist in which language from Wikidata and writes the links into every language file; `tests/test_i18n.py` requires one per projection, and `scripts/e2e_smoke.py` checks that the link follows the projection and the language

## 2026-11-17 — Spilhaus world ocean map (on `feat/spilhaus`)

### Added
- An 18th projection in a new "Square" family: Spilhaus' world ocean map in a square (1979), where the oceans form one body of water and the continents sit at the edges. The globe turns to its aspect and unfolds into it, from or to any other projection. In every language, with its own "Did you know?"
- `static/js/data/spilhaus.js`, adapted from riatelab/bertin (MIT, after Torben Jansen), since no D3 library ships it

### Changed
- The polar route becomes the aspect route: a projection declares the rotation it is drawn at (`aspect`, was `polarRotation`), and the globe spins on all three angles and unfolds into that projection's own shape and clip

### Fixed
- The morph only clamps latitudes off the poles where a projection sends a pole to infinity (Mercator); everywhere else the 0.01° shift opened notches at Spilhaus' corners until the morph ended

## 2026-11-17 — Shareable link (on `feat/share-link`)

### Added
- The address bar holds the link to the map on screen: the projection and the view are in its hash (`#p=robinson&v=africa`). Opening such a link shows that map straight away, without the welcome modal or the tour (still on the ? button). The URL is rewritten in place, so Back still leaves the app; a globe turned by hand keeps only the projection, and an unknown id in the link is ignored
- `tests/js/share-link.test.mjs` for reading and writing the link; `scripts/e2e_smoke.py` opens a link and checks the URL follows the map

### Fixed
- The sidebar lights the projection the map shows even when it was not clicked (a shared link)

## 2026-11-17 — Distortion circles from the info panel (on `feat/tissot-shortcut`)

### Added
- A "Show the distortion circles" pill beside the "Distorts" title of the info panel. It is the same switch as the toolbar's # button: either one turns the Tissot circles on or off, and both show the same state. In every language

### Changed
- The Tissot grid's visibility is a store slice (`tissotVisible`), written by `tools/tissot.js` and requested by the `tissot:requested` event, so that the info panel can offer the switch without importing a tool
- `scripts/e2e_smoke.py` checks that the pill and the # button stay in step

## 2026-11-15 — "Did you know?" in the info panel (on `feat/did-you-know`)

### Added
- A fifth column in the unfolded info panel, "Did you know?", with one anecdote per projection (Web Mercator's square, The West Wing's Gall-Peters episode, flat-earth maps, the Planck sky map…), in every language. It is a little wider than the other four so that the longer text doesn't make the panel scroll
- `tests/test_i18n.py` requires the anecdote for every projection

## 2026-11-08 — Tour bubble and short windows (on `fix/tour-panel-credit`)

### Changed
- The onboarding step on the info panel puts its bubble above the panel, with an arrow pointing down, instead of at the top of the screen

### Fixed
- On a desktop window 501 to 640 px tall, the unfolded info panel and the map credit covered the toolbar's last buttons: zoom now sits beside the tools at the top, and the panel's columns get the height that frees
## 2026-11-08 — README screenshots (on `docs/readme-assets`)

### Changed
- The README's screenshots, transition GIF and link preview show the bottom info panel instead of the old floating card

## 2026-11-05 — Info panel along the bottom of the map (on `feat/info-panel`)

### Changed
- The facts about the projection move from a floating card behind the i button to a panel along the bottom of the map, shown by default. It has three states: a one-line bar with what the projection preserves, four columns unfolded with its chevron, and closed with ✕ so that the map takes the whole height (the i button brings it back). The state is kept for the next visit
- On a phone the terms stack upright, and on its side the panel lies over the map, clear of the toolbar

### Added
- An onboarding step on the bar, which bounces to show that it moves up and down
- `scripts/e2e_smoke.py` walks the panel's states and the new tour step; `scripts/text_fit.py` measures the panel in every language. `render_fingerprint.py` and `perf_transitions.py` run with the panel closed, so the map keeps the size their reference numbers were taken at

## 2026-11-05 — Clearer texts for Mercator and the Brazil view (on `fix/info-texts`)

### Changed
- Mercator's "Best for" says why sailors used it for four centuries and that satellite navigation has made it less vital
- The Brazil-centred view says plainly that north at the top is a convention, in every language

## 2026-11-05 — Portuguese welcome text (on `fix/pt-welcome`)

### Changed
- The Portuguese welcome modal reads more naturally, following a native speaker's review

## 2026-11-03 — Credit in the map's corner (on `feat/credit-corner`)

### Added
- A "© Binardino · GitHub" link in the bottom-right corner of the map, on desktop only; a phone keeps the welcome modal's credit

### Changed
- The floating cards stop 20 px higher so that they never cover that link

## 2026-11-01 — Credit (on `chore/credit`)

### Added
- A "© Binardino" line in the welcome modal, linking to the GitHub profile

## 2026-11-01 — A phone on its side (on `fix/mobile-landscape`)

### Fixed
- The map follows its container when the screen turns or the window resizes, with the grid, the compared countries and an upside-down view; a turn during a morph waits for its end
- A phone on its side gets the drawer too, even when it is wider than 768 px, so that the map keeps the whole screen
- On a phone on its side, the toolbar sits in two columns inside the screen, the drawer shows its lists side by side, and the language and compare cards scroll instead of leaving the window
- The page height follows the space the mobile browser's bars leave free

### Added
- `scripts/text_fit.py` also checks a phone on its side and the compare card; `scripts/e2e_smoke.py` turns the phone and plays the tour on its side

## 2026-11-01 — Publication on GitHub Pages (on `chore/deploy-pages`, `chore/site-url`, `chore/site-subpath`)

### Added
- A `deploy` job in the workflow: once the tests pass, a push to `main` publishes the site as a static export
- The site's address and image in the link preview tags

### Changed
- `docs/deployment.md` describes GitHub Pages instead of Render
- The site's paths are relative, so that it works in the `/map-projektor/` subfolder of the domain

## 2026-11-01 — Language picker (on `feature/language-picker`)

### Added
- A language button in the toolbar opening a card with every language under its own name, in alphabetical order
- The same choice as a dropdown in the welcome modal, for someone who cannot read the page yet, and a tour step pointing at the button
- The app starts in the browser's language when we have it; a choice is remembered between visits
- Translations in 18 languages: Mandarin (simplified), Hindi, Spanish, French, Arabic, Bengali, Portuguese (Brazil), Russian, Urdu, Indonesian, German, Japanese, Turkish, Italian, Polish, Ukrainian and Greek. A key a translation lacks shows in English
- A note in the language card says when the texts were translated by an AI and not checked by a person who reads the language
- Arabic and Urdu read right to left inside the panels; the sidebar stays on the left and the map is never mirrored
- A short note in the welcome modal: borders and names are adapted from Natural Earth, are shown for reference, and some are disputed
- `scripts/fetch_geodata.py` can apply corrections to the map data, so that a refresh keeps them
- The "Select a projection" title stays in view while the list scrolls
- The view list takes at most half of the sidebar and scrolls, so that a short window still shows projection buttons in tall scripts
- Noto Sans fonts, fetched only for the language on screen, for the scripts Quicksand lacks
- `scripts/text_fit.py`, part of `check_all.sh`: every text must fit its box in every language, on a desktop and a phone window
- Country names per language in `static/i18n/countries/`, generated by `scripts/fetch_geodata.py` from Natural Earth: the compare card shows, sorts and searches them in the language on screen, English names still being found

## 2026-10-31 — Publication preparation (on `chore/publication-prep`)

### Added
- `static/social-preview.png` (1280x640), regenerated by `scripts/capture_readme_assets.py` with the other images
- Page description, Open Graph tags for link previews, and a favicon

### Security
- D3 and d3-geo-projection are pinned to exact versions, so a new release on the CDN cannot change the live site without a deploy

### Fixed
- The tour and the README no longer mention clicking a country, which was removed long ago
- Wrong claims in the projection texts: the Sinusoidal's true distances (every parallel and the central meridian, not every meridian), Gall-Peters' stretch near the poles (flattened, not stretched vertically), Greenland on Mercator (as large as Africa, not larger)

### Changed
- All interface texts edited for plainer wording and written in British English
- The "Brasil-centered" view is now "Brazil-centred", and its description also cites the south-up world map announced in 2025 by Brazil's IBGE
- The projection card opens on an "Origin" line: who created the projection, when, and where they came from. A projection now takes five strings instead of four
- `scripts/perf_transitions.py` does one unmeasured polar round trip before measuring, so that the first polar route no longer flaps around the 24 ms ceiling

## 2026-10-31 — Onboarding opens on a demonstration (on `feature/onboarding-demo`)

### Changed
- The tour now **shows the idea before the controls**: closing the welcome modal unfolds the globe into Mercator, the first bubble points at Greenland's size, and "Next" morphs the map into Equal Earth with a second bubble on what just changed. The two steps replace the former "Pick a projection" one (5 steps instead of 4)
- During these two morphs the bubble steps aside and the page is not dimmed, so the map is all there is to watch; on mobile the drawer stays closed and the bubble sits at the bottom
- Only when the tour plays (first visit, or the `?` button): a returning visitor stays on the globe. Skipping the tour leaves the map where the demonstration put it
- Larger text in the welcome modal and the tour bubble (15 px instead of 13), with a bubble widened to 320 px to keep the same line length

## 2026-10-31 — Drag a country across the map (on `feature/country-drag`)

Feature 32. In comparison mode a country now behaves as on "The True Size Of…": dragged across the map, it grows, shrinks and bends as the projection does at the place it is over.

### Changed
- A compared country is **moved on the sphere and projected again** at every pointer move, instead of being projected once and slid on the screen (which kept its size wherever it went). Works in the 17 projections, every view (upside-down included) and at any zoom; up to 5 countries, each dragged on its own
- The country stays upright while it travels: its north keeps pointing at the local north
- A dragged country keeps its place on Earth when the view changes, and goes back home when the projection changes
- Comparison card description rewritten for the new behaviour
- The comparison card's projection dropdown now starts on "Drawn as on the map" and follows the map; choosing a projection draws every compared country under it (one projection for all, so they stay comparable), still draggable and deforming by that projection's rules

### Added
- `core/sphere-move.js`: rigid rotation of a GeoJSON shape across the sphere (pure maths, no D3), with unit tests for the anchor, the kept distances, the orientation and the poles/antimeridian
- e2e scenario `country_drag`: Greenland dragged to the equator of a Mercator map shrinks by more than half and stays there after a projection switch

### Fixed
- The country list of the comparison card could only be closed by picking a country: a click anywhere outside it now closes it

## 2026-10-12 — Map view abstraction (on `refactor/map-view`)

Last step of the frontend modularization. Nothing changes on screen: the UI text snapshot and the render fingerprint (17 projections × 2 views) are identical.

### Changed
- A map is now a **view** object (`core/map-view.js`: SVG, layers, zoom, projection) created by `createMapView`. The main map is one view (`mainView` in `core/scene.js`); rendering, animations and the camera take the view they work on instead of reaching for module-level SVG groups
- The layer stacking order is declared once (`LAYER_ORDER`) instead of following the order of a dozen `append` calls
- Overlay tools (distortion grid, reference lines, flight path) draw in every view that has their layer, so the "mirror onto both comparison panels" code is gone
- The `frame` event carries `{ view, projection }`
- `makeProjection` is a method of the view (`view.makeProjection`), since the fit depends on the view's size; `updateGlobeBackground` is folded into `view.render()`
- Side-by-side comparison (still not loaded) is rebuilt on two views: `tools/side-by-side.js` goes from 173 to 92 lines. Its panels are now created on entering the mode and destroyed on leaving it; they remember their projections but not their pan/zoom

### Added
- `tests/js/map-view.test.mjs`: layer order and unknown-layer validation

## 2026-10-06 — Continuous integration (on `ci/tests`)

### Added
- A GitHub Actions workflow runs pytest and the JS unit tests on every pull request and on each push to `main`; the README shows its status badge. The Playwright scripts and the perf harness stay local (`scripts/check_all.sh`)

## 2026-10-06 — Repository polish before publication (on `docs/repo-polish`)

### Changed
- The project is renamed **map-projektor** (GitHub repository and `pyproject.toml`); the old repository URL redirects
- README rewritten: it opens on a screenshot, a GIF of the transitions and a gallery, and its feature list matches what the app shows today (the old one still advertised side-by-side comparison and continent colours)
- `docs/superpowers/` is now `docs/design/`
- The author email in `pyproject.toml` is the GitHub noreply address

### Added
- `scripts/capture_readme_assets.py` regenerates the README screenshots and GIF from the running app
- `CONTRIBUTING.md`: setup, code layout, adding a projection, the checks to run
- `LICENSE`: the project is released under the MIT license; the README credits Natural Earth, D3 and the Quicksand typeface

### Removed
- `docs/sprint-board.html`, a static copy of the live sprint board

## 2026-10-03 — Onboarding tour (on `feat/onboarding-tour`)

### Added
- A four-step guided tour starts when the welcome modal closes: each step highlights a control (projection list, view list, toolbar, zoom buttons) and explains it in a small bubble beside it, with **Next** and **Skip tutorial** (Esc skips too). It shows once per browser; the new **?** button at the bottom of the toolbar replays it. On mobile the drawer opens for the two sidebar steps
- `e2e_smoke.py` walks the tour (desktop, skip/Esc, mobile); the UI text snapshot records its four steps

## 2026-09-29 — Cards together, offline Docker build, perf baseline

### Fixed
- The info and compare cards can stay open together, stacked top-right (compare first, info below it): opening info no longer closes the compare card and wipes the picked countries. Only the info card shrinks and scrolls on a short window
- The Docker build no longer needs network access: the generated `world.geojson` and `terrain.geojson` are committed, and the build only downloads them when they are missing

### Changed
- `tests/perf_baseline.json` regenerated: an A/B run showed the old baseline's own commit flagging 30–44 transitions on this machine, so the drift was environmental, not a code regression

### Added
- `render.yaml`: a Render Blueprint deploying the Docker image (free plan, auto-deploy from `main`); `docs/deployment.md` rewritten around it

## 2026-09-28 — UX feedback before deploy (on `fix/ux-feedback`)

### Changed
- The welcome modal keeps only the short pitch: the "How it works" list goes (a progressive onboarding is planned for V2), and a **Got it!** button closes it and starts
- Views are listed Europe, China, Africa, America, Oceania, then the upside-down view, renamed "Brasil-centered" so it fits on one line in the sidebar

### Fixed
- The info and compare cards follow the light/dark theme instead of staying dark; dark mode looks exactly as before
- After an update the browser could mix a new page with an old cached stylesheet or text file (a raw `welcome.cta` key on the button): static files are now served with `Cache-Control: no-cache`, so they are revalidated (a cheap 304 when unchanged)

## 2026-09-26 — Store and events (on `refactor/state-events`)

No change to what the app shows (UI text snapshot, render fingerprint and e2e unchanged after every step).

### Changed
- One observable store (`static/js/state.js`) replaces the temporary state object: `projectionId`, `busy`, the active view (`recenter`, now with the chosen `preset`), `language` and the flight path mode, each with a single writer. The GeoJSON moves to `data/geodata.js`, loaded once
- The core no longer calls the UI or the tools: animation frames, settled views, projection clicks and language changes are events the distortion grid, reference lines, compare overlay, sidebar, info card and drawer subscribe to
- The UI builders are idempotent and re-render on `language:changed`; `setLanguage()` loads a language and re-renders everything (the picker is Feature 31). The app itself starts through it

### Fixed
- An exception in the middle of a projection morph or view change no longer leaves the whole UI locked: `runExclusive` clears the busy flag in `finally`

## 2026-09-26 — Projection capabilities, config and colour tokens (on `refactor/registry-config`)

No change to what the app shows or does (render fingerprint, UI text snapshot and e2e unchanged; 15 of 17 screenshots byte-identical, the other two within anti-aliasing noise).

### Changed
- Projections declare their behaviour with capability fields (`globe`, `clipAngle`, `fit`, `polarRotation`, `recenterable`, `tilted`) instead of id checks spread over the code; adding a projection is one object again
- `getProjection(id)` replaces the repeated `PROJECTIONS.find(...)` and throws on an unknown id
- Every animation duration is named in `TIMING` (`static/js/config.js`), with the other tunable values (zoom range, drag sensitivity, geometry tolerances, Tissot spacing, compare limit, data URLs); the perf harness reads the polar-route timings from it
- Every colour is a CSS token in `:root`, including the compare and true-size palettes, which the JS reads once

### Added
- `tests/js/projections.test.mjs`: `getProjection` and registry invariants

## 2026-09-26 — Perf baseline refresh (on `test/perf-baseline-refresh`)

### Changed
- `scripts/perf_transitions.py --write-baseline` records the median of 3 runs: a single run's dropped-frame counts wander by several frames, so a one-run baseline could enshrine a lucky 0
- `tests/perf_baseline.json` regenerated on a quiet machine: covers the America- and Oceania-centered views (the old `usaPacific` entries are gone) and the zoom scenarios

## 2026-09-26 — ES-module split (on `refactor/es-module-split`)

No change to what the app shows or does: the UI text snapshot, the render fingerprint and the e2e smoke test are identical before and after every commit, and every top-level statement of the old `map.js` reappears verbatim in the modules.

### Changed
- `static/js/map.js` (2 347 lines) is split into 24 ES modules under `data/`, `core/`, `ui/` and `tools/` (largest: 300 lines), loaded from `main.js`. Code was moved, not rewritten; `i18n.js` is a module too
- The seven variables that code in other sections reassigns (current projection, animation flag, world/terrain data, recenter rotation/tilt/flip) live on one `state` object (`core/state.js`), since imported bindings are read-only
- Core reaches the tools only through `tools/index.js`. Side-by-side comparison, flight path and true size, unreachable since the redesign, are no longer loaded; `tools/index.js` gives core inert stand-ins for them
- Every module is `<link rel="modulepreload">`ed: loading them level by level cost ~160ms of cold load at 40ms latency; with the preload, cold load matches the single `map.js` within noise

### Added
- `tests/js/layering.test.mjs`: layers import downwards only (`data` < `core` < `ui`/`tools` < `main`/`debug`); the core → ui calls that PR 4 turns into events are listed as temporary exceptions
- `tests/js/modulepreload.test.mjs`: the preload list in `index.html` equals the static import graph
- The JS unit tests import the modules directly; the `vm` harness is gone

## 2026-09-26 — Refactor safety net (on `test/refactor-safety-net`)

No change to what the app shows or does; these checks give the upcoming modularization of `map.js` an objective yardstick.

### Added
- Read-only `window.__app` debug hook in `map.js` (projections, views, current state, `makeProjection`); the perf harness reads app state through it instead of bare globals
- `scripts/ui_text_snapshot.py`: golden snapshot of every user-visible string across 9 UI states (`tests/ui_text_snapshot.json`)
- `scripts/render_fingerprint.py`: SHA-256 of every drawn country and terrain path for the 17 projections under the Europe- and China-centered views, plus 5 projected control points per projection (`tests/render_fingerprint.json`)
- `scripts/e2e_smoke.py`: 7 scenarios through the main user paths (welcome modal, view kept across projection switches, polar route, camera, distortion grid, cards, mobile drawer), failing on any page error or missing i18n key
- `tests/js/`: Node built-in test runner unit tests for `t()` and the light geometry used by transitions, no npm dependency
- `scripts/check_all.sh`: runs all of the above plus pytest and the perf harness, stopping at the first failure

## 2026-09-26 — Colleague test feedback (on `feature/colleague-feedback`)

### Fixed
- The info and compare cards are docked top-right, beside the toolbar, instead of bottom-right over it. The compare card's country list no longer runs off the bottom of the screen
- The map can no longer be dragged out of the window: panning stops when the map's edge reaches the window's edge (`zoom.translateExtent` on the projected sphere). Mercator's poles stay reachable
- The compare overlay now sits on the same country in the map on screen. Each projection places a country at its own position, so France drawn under Equirectangular used to land on Chad in a Gall-Peters map. It is re-drawn after every projection or view change (it used to stay frozen), and hidden when the country is on the far side of the globe
- Mouse-wheel zoom eases each notch over 150ms instead of jumping ~15% in one frame. The largest per-frame zoom step went from 14.9% to 4.4% (`scripts/perf_transitions.py`, new zoom scenarios)

### Added
- The compare overlay can be dragged across the map: grabbing it moves it, while dragging anywhere else still pans. A wide invisible grab area keeps tiny countries (Luxembourg) grabbable. A projection or view change puts it back on the country
- Compare up to five countries at once under one shared compare projection, each in its own colour, listed with a show/hide checkbox and a remove button. The search field locks once five are picked
- France's comparison includes its overseas collectivities and TAAF (French Polynesia, New Caledonia, Wallis and Futuna, St-Pierre-et-Miquelon, St-Martin, St-Barthélemy)
- Oceania-centered view (150°E)

### Changed
- On the orthographic and azimuthal equal-area views, the recenter presets also tilt the globe so their region sits in the middle of the disc. Flat maps keep a longitude-only rotation (tilting them turns them oblique)
- "USA / Pacific-centered" becomes "America-centered" (90°W), with the whole of the Americas facing the viewer on the globe

## 2026-09-25 — Comparison mode label typo (on `fix/comparison-mode-typo`)

### Fixed
- The comparison tool's tooltip and screen-reader label read "Comparation mode"; it now reads "Comparison mode"

## 2026-09-25 — Smoother coastlines during transitions (on `perf/douglas-peucker-light-geometry`)

### Changed
- The simplified geometry that transitions redraw each frame used to drop any vertex within 1° of the last kept one, which flattened Italy, Greece and Norway into crude polygons during every morph. It now uses Douglas-Peucker at 0.3°, which keeps the points that shape a coastline. 0.2° looked slightly smoother but tripled the dropped frames in the headless perf run. 0.3° costs the same per frame as the old rule (`scripts/perf_transitions.py`: no regression vs baseline)

## 2026-09-25 — Reference lines (on `feature/reference-lines`)

### Added
- New toolbar button (globe icon, between the distortion grid and the theme toggle) that shows/hides the equator, both tropics (±23.44°), both polar circles (±66.56°) and a meridian every 15° (one per hour of Earth's rotation). The equator and Greenwich are drawn heavier, and the named parallels dashed, in an atlas red (`--reference-line` theme token) so they read as distinct from the navy Tissot grid when both are on
- The lines live in `worldGroup`, so they follow recentred views and the upside-down flip. They are re-projected wherever the view settles and on every animation frame (blend, polar spin, recenter rotation, and the coin flip's edge-on swap)
- Parallels are densified (a vertex every 2°) so they follow their latitude instead of bowing along great arcs; meridians go through the equator because pole-to-pole is antipodal
- Cost: ~0.4–0.7ms per animation frame when on (Tissot is ~5–7ms); no change when off. No labels, main view only (compare panels are isolated for now)

## 2026-09-25 — Land-coloured globe flash on the polar route (on `fix/ortho-blend-cut-at-90`)

### Fixed
- Regression from the pink-bands fix below: at exactly 90° (the last frame of a fold onto the globe, or the first of an unfold), the antimeridian cut combined with the clip circle turned countries inside out, so the whole globe was painted land colour. Ordinary switches replace that frame with the final render before it is shown, but the polar route (e.g. Mercator → North Polar) leaves it on screen between the fold and the spin, as a one-frame flash. The cut is now only added once the circle is wider than a hemisphere; below that, the circle already hides the back seam
- Driving the real transition loop, including the exact start and end frames: inside-out countries at the orthographic end went from present in every ortho transition to none, and the bands stay fixed (0 oversized shapes)

## 2026-09-25 — Pink bands during orthographic transitions (on `fix/ortho-blend-pink-bands`)

### Fixed
- Switching between the orthographic globe and any flat projection in a recentred view (South America, USA/Pacific, China, Africa) drew wide horizontal land-coloured bands across the map for most of the morph. These blends animate a clip circle from 90° to 179.9°, but a near-180° circle only punches a tiny hole at the antipode and never cuts along the back meridian, so countries straddling it (Canada and Peru in the China view, China and India in the Pacific one) kept vertices on both edges of the map. `animateBlend` now applies the antimeridian cut before the clip circle
- Real blend loop, 5 flat projections × 5 views × both directions: country shapes drawn more than 4× their normal area went from 721 to 0. Cost: about +1.3ms per frame of path generation, on orthographic blends only

## 2026-09-24 — Full-width sidebar rows (on `fix/sidebar-full-width-rows`)

### Fixed
- Every projection and view button in the left sidebar now spans the full row (minus its 12px side margins), so the hover and selected highlights are all the same width. A `<button>` shrinks to its label even with `display: block`, so each highlight used to be as wide as its text (68px for "Aitoff", 215px for "South America (upside-down)")

## 2026-09-24 — Pink ocean during transitions (on `fix/light-geometry-inverted-rings`)

### Fixed
- During projection morphs and recenter spins the ocean was often painted over in land colour. Thinning three small concave islands (Gotland, Sumbawa, Unalaska) down to a triangle reversed their winding, and on a sphere a reversed ring means "the whole globe minus the island". `thinPolygon` now keeps a polygon unthinned when its thinned version covers more than a hemisphere; only those three islands are affected, so the light geometry's speed-up is unchanged
- Replaying the user's recorded sequence: frames with no visible ocean went from 269/401 to 0 caused by this bug (the remaining ones come from the old upside-down flip, fixed separately in PR #31)

## 2026-09-24 — Coin flip for the upside-down view (on `fix/recenter-coin-flip`)

### Fixed
- Entering or leaving "South America (upside down)" turns the map over like a coin about the equator: it thins towards the equator, goes edge-on, then widens back mirrored. It used to fold towards the top of the screen, vanish for several frames, then slide back in diagonally, because the fold scaled about the SVG's top edge instead of the equator
- One eased 0→180° turn (900ms, `scaleY = cos(angle)`) replaces the two 300ms folds; the sphere rotation is swapped at the edge-on midpoint, where it can't be seen. The resting mirrored state is unchanged

## 2026-09-21 — String extraction (i18n groundwork)

### Changed
- Every user-visible string moved out of `map.js` and `index.html` into `static/i18n/en.json` (flat key → string, ~110 keys), read via `t()` and `data-i18n*` attributes (`static/js/i18n.js`). No visible change: a before/after dump of every text, tooltip, aria-label and placeholder (96 strings at launch, all 17 projections, all 5 views) is identical
- `PROJECTIONS` and `RECENTER_PRESETS` keep only ids, geometry and grouping; names, tradeoffs and view labels come from the dictionary
- The compare card's projection list is built in `init()` after the language loads (it used to be filled at script load, which showed raw keys)

### Added
- `tests/test_i18n.py`: fails when markup or code asks for a key missing from `en.json`, or a projection/view lacks one of its texts

### Not extracted
- Each projection's `description` field (no longer displayed since the Figma redesign) and the flight-path / true-size strings (no visible UI): left as they are rather than translated for nothing

## 2026-09-21 — Welcome modal

### Changed
- The help modal is now a welcome modal: it opens on every launch (no more `mapProjektorHelpSeen` flag) with a "Welcome to Map Projektor!" title, a short plain-spoken pitch on why flat maps have to compromise, then a "How it works" list
- Its copy was rewritten in a plainer voice and now names the controls that actually exist — the old text still described the "Show Distortion Grid", "Draw Flight Path" and "Compare True Size" buttons the Figma redesign removed
- `scripts/perf_transitions.py` closes the modal after loading instead of pre-setting the old localStorage flag

## 2026-09-21 — Transition perf + view persistence (on `perf/light-geometry-transitions`)

### Changed
- Transitions reproject a thinned copy of the country/terrain geometry (`buildLightGeometry`: vertices closer than 1° dropped, sub-degree islands skipped) instead of the full 21k-vertex world; path generation per frame drops from ~46ms to ~14ms. The final render still uses the full data, so the resting map is unchanged (specks under ~4px only reappear once the morph ends)
- Blended projections resample at 2px precision (was D3's 0.5px default) — invisible while moving, ~1ms/frame saved
- Switching projection now keeps the active view (China, USA/Pacific, Africa, upside-down) — the morph carries its rotation instead of snapping back to Europe. Albers and the polar views can't be recentred, so they ease back to Europe-centered first
- "World View" renamed "Europe-centered" (id `world` unchanged)
- Perf harness: hard 24ms average-frame ceiling and 1.15x baseline tolerance (was 1.5x, which let a ~25ms baseline pass unnoticed); new `view china: …` cases cover view-preserving transitions

### Added
- "Africa-centered" view (centred near 20°E)

### Measured (headless Chromium, software raster)
- Average frame ~27ms → ~20ms on standard transitions, polar route ~43ms → ~22ms (twice as many frames rendered). Floor in this environment is ~16.9ms (pure-CSS flip), so remaining cost is mostly rasterisation, not JS

## 2026-09-20 — South America flip fix + transition perf harness (on `feature/figma-redesign`)

### Fixed
- South America (upside-down) recenter: entering/leaving it no longer runs a visible longitude-rotation sweep before the mirror flip — the sphere now folds edge-on, swaps rotation while invisible, then unfolds mirrored, reading as one clean paper-flip instead of a distorted diagonal spin
- Terrain and Tissot overlays no longer re-run their full D3 enter/exit data join on every animation frame (`renderTerrain`/`renderTissot` → new `updateTerrainPaths`/`updateTissotPaths` for per-frame repaints) — same patch count every frame, only the `d` attribute needs updating mid-animation

### Added
- `scripts/perf_transitions.py`: headless-Chromium (Playwright) perf regression check for every projection switch and recenter preset, comparing avg-frame-time / dropped-frames against a committed baseline (`tests/perf_baseline.json`). Run via `poetry run python scripts/perf_transitions.py`; `--write-baseline` to update the reference after a verified improvement. Not wired into `pytest` — kept as a separate, deliberately-run command since it drives a real browser and takes ~1-2 minutes

### Known limitation
- Per-frame reprojection of ~170 country paths (the documented core of the projection-blend animation, avoiding path-string interpolation bugs) remains the dominant cost on most transitions (~20-24ms avg frame, noticeable dropped frames in headless measurement) — not addressed here; would need a larger rendering change (e.g. Canvas/WebGL) to fix. South America's flip is exempt since it's now pure CSS transform (GPU-composited, 0 dropped frames measured)

## 2026-09-12 — Onboarding help modal

### Added
- Help modal explaining the app's core principle (no projection can preserve shape, area, distance and direction all at once) plus a short pointer to each control — opens automatically on first visit (`localStorage` flag) and reopenable at any time via a new "?" button in the sidebar header

## 2026-09-12 — Per-projection tradeoffs panel

### Added
- `#projection-info` now has a collapsible "Preserves & distorts" section for the active projection, listing what it preserves, what it distorts, and what it's best suited for — collapses automatically on every projection switch

## 2026-09-12 — Terrain overlay cleanup

### Fixed
- Removed "Plateau" from the mountain terrain classification — it was grouping large elevated-but-flat regions (Brazilian Highlands, Mexican Altiplano, Australia's Western Plateau) with real mountain ranges, making Spain, Portugal, Mexico, and Brazil render as almost entirely "mountain". Verified against country geometries: Spain 18%, Portugal 0%, Mexico 44%, Brazil 6%, Australia 10% mountain coverage, down from near 100%
- Dissolved overlapping same-kind terrain polygons (`shapely.unary_union`) into one shape per kind before export — adjacent/overlapping named sub-ranges no longer stack their semi-transparent fill into visibly darker blotches
- Australia's East coast mountain band (Great Dividing Range) remains visually broad — a real limitation of Natural Earth's generalization at this data resolution, not a classification bug

## 2026-09-12 — Globe sphere outline

### Fixed
- The Orthographic (globe) view now draws the sphere's own edge as a real shape (ocean-colored, with a stroke), instead of relying on the flat background rect — previously the globe disc and the void behind it were painted the same color, so the globe's boundary was invisible
- Also added to both comparison panels when either shows Orthographic

## 2026-09-12 — "Compare its true size" shortcut from country search

### Added
- New "Compare its true size" button, shown whenever a country is selected via the main search (or a direct map click) — adds it straight to the True Size Of... draggable list without having to search for it again in that tool's own panel

## 2026-09-11 — "True Size Of..." country comparison

### Added
- New "Compare True Size" tool in the sidebar (dedicated search + checklist, independent from the main country search): pick several countries, each spawns as a draggable, colored silhouette at its true geographic position under the current projection
- Shapes can be dragged freely anywhere on the map to compare apparent sizes; switching projection snaps every shape back to its true geographic position under the new projection rather than keeping the dragged offset
- Colors cycle through a fixed palette in the order countries are added; unchecking a country (✕ in the list) removes its shape
- Scoped to the main view only, same precedent as the terrain overlay and globe-drag rotation — not available in comparison mode

## 2026-09-11 — Flight path in comparison mode

### Fixed
- The flight-path tool now works in comparison mode: each panel gets its own `flightPathGroup` and click handler (using that panel's own projection/zoom), instead of the click handler being wired only to the (hidden-in-compare) main map — previously nothing happened when clicking a panel with the tool active
- Removed the compare↔flight-path mutual exclusion, no longer needed now that both can render together; the A/B endpoints remain a single shared pair mirrored onto both panels, same convention as the Tissot overlay

## 2026-09-09 — Camera reset on projection switch

### Changed
- Switching projection now dezooms/re-centers the free camera back to the standard view before running the morph, instead of carrying over whatever pan/zoom the user left it at — fixes inconsistent framing when switching in/out of Mercator (or any projection) while zoomed in
- New reset-view button (bottom-right corner of the map) resets the camera to the standard view at any time

## 2026-09-09 — Collapsible country search

### Changed
- Country search is now hidden behind a search icon button instead of a top-level input, per UX designer feedback; selecting a country (via search or a direct map click) still reopens the panel so its "Reset view" control stays reachable

## 2026-09-09 — Terrain overlay: mountains, deserts, forest basins

### Added
- Terrain patches rendered decoratively on the main map, sourced from Natural Earth's physical regions dataset: mountain ranges/plateaus in brown (Alps, Andes, Himalayas, Rockies...), deserts in sandy tan (Sahara, Gobi, Kalahari, Atacama...), and the Amazon/Congo basins in green as a rough proxy for tropical rainforest extent — Natural Earth has no dedicated forest layer, so this is an approximation, not real canopy data
- New `/data/terrain.geojson` route and pipeline step in `scripts/fetch_geodata.py`

## 2026-09-09 — Animated distortion grid

### Changed
- The Tissot's Indicatrix distortion grid now redraws on every frame of a projection transition (both regular blends and the polar fold/spin/unfold route) instead of only refreshing once the transition finishes

## 2026-09-08 — UX feedback pass: colors, camera, Mercator, default view

### Changed
- Softened the default theme's ocean color and country border color (less saturated blue, less red in the borders)
- Replaced the zoom-locked-to-selection model with a free camera: clicking a country or a search result gently centers/zooms on it, but pan (drag) and zoom (wheel/pinch) are always free afterward, independently in each comparison panel too
- App now defaults to the Orthographic (globe) view on load instead of Mercator, with a dedicated darker background for the space outside the sphere disc
- Dragging on the Orthographic globe now rotates the sphere itself (reveals the far side), instead of panning the screen — wheel/pinch still zoom as on every other projection

### Fixed
- Mercator no longer renders with large empty margins on both sides — it was fitting to the viewport's height (its bounded aspect ratio is close to square) instead of its width; now fits to width, like standard Mercator world maps
- Mercator's polar regions (Greenland's north, northern Russia, Antarctica) are no longer permanently cropped away — they extend past the initial frame and are reachable by panning the free camera up/down

## 2026-09-07 — Docker containerization

### Added
- `Dockerfile`: multi-stage build (Poetry install → slim runtime image, non-root user), generates `app/data/world.geojson` at build time so the container is standalone at runtime, binds to `$PORT` (defaults to 8000)
- `.dockerignore` to keep the build context small
- `docker-compose.yml` for a one-command local run
- README section documenting `docker build` / `docker run` / `docker compose up`

## 2026-09-06 — Sidebar UX reorg

### Changed
- Promoted the projection list and theme switcher to sit right after country search, since switching projections is the app's primary interaction
- Regrouped Compare Projections, Show Distortion Grid, and Draw Flight Path under a de-emphasized "Tools" panel further down the sidebar (reduced font-size/opacity vs. the primary list)

## 2026-08-05 — Mobile layout, Tissot fix, persistent zoom & recentered projections

### Added
- Responsive layout: off-canvas sidebar drawer (hamburger toggle + backdrop) under 768px; comparison mode stacks its two panels vertically instead of side by side
- Graticule (meridian/parallel) lines under the Tissot indicatrix overlay, so the distortion grid reads visually as a grid instead of isolated circles
- Selecting a country and switching projection now dezooms to the world view, runs the transition, then rezooms on the same country — instead of dropping the selection outright
- Mouse wheel zooms in/out on the selected country (centred on its bounding-box centre, clamped to 1×–6× past the default framing)
- Recenter View presets: China-centered, USA/Pacific-centered, and South America upside-down — curated examples showing that the default Europe-centered map is itself a cartographic convention, not a neutral baseline. Disabled on projections where it wouldn't compose meaningfully (Albers, both polar views).

### Fixed
- Sidebar hamburger button only opened the drawer, never closed it on a second click

## 2026-08-04 — Tissot's Indicatrix

### Added
- Distortion grid overlay ("Show Distortion Grid"): a 30° grid of geographic circles that render as ellipses under projection, revealing local distortion — the standard cartography tool for comparing projections objectively
- Overlay mirrors onto both panels when comparison mode is active

## 2026-08-03 — Country search & side-by-side comparison

### Added
- Country search and click-to-zoom: search or click a country to pan/zoom and highlight it, for comparing its apparent size across projections
- Side-by-side comparison mode: two independently selectable projections rendered at once, with synced country search/selection across both panels
- Theme selection now persists across page reloads via `localStorage`
- `README.md` with setup, project structure, and extension instructions

## 2026-07-04 — Polar projections

### Added
- North Polar and South Polar azimuthal equidistant projections
- Dedicated polar transition route: fold onto the orthographic globe → spin to the target pole → unfold, avoiding the visual sweep of a direct blend between a flat projection and a polar disc

## 2026-07-03 — Animation & theme simplification

### Changed
- Simplified the transition animation pipeline
- Switched the default UI theme to Blue

## 2026-06-09 — Sprint 7: visual polish

### Added
- Gall-Peters projection
- Dark Mode theme and runtime theme switcher

### Fixed
- Natural Earth 50m data, antimeridian clipping, and Orthographic transition rendering
- Coordinate-count mismatches during projection transitions guarded against

## 2026-06-08 — Core app: map, projections, animation

### Added
- FastAPI server (index, GeoJSON, static routes)
- One-shot GeoJSON data pipeline (Natural Earth fetch + Douglas-Peucker simplification via Shapely)
- Full D3 world map with a dynamically built sidebar and instant projection switching
- Animated projection transitions via `d3.interpolateString` morphing

## 2026-06-07 — Project setup

### Added
- Initial project scaffolding: dependencies, `CLAUDE.md`, `.gitignore`
- Design spec and implementation plan
