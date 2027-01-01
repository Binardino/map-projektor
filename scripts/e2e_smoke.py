"""End-to-end smoke test: walks the main user paths in headless Chromium.

Complements the golden files (UI text, render fingerprint), which only
compare end states: this checks that things *happen* — modals close, views
survive a projection switch, the camera moves and resets — and fails on
any page error or missing translation key logged along the way.

Deliberately a script, not part of pytest: like the perf harness it drives
a real browser and takes about a minute.

Usage:
    poetry run python scripts/e2e_smoke.py
"""
import sys
import time

from playwright.sync_api import sync_playwright

from perf_transitions import BASE_URL, skip_tour, start_server, stop_server

VIEWPORT = {"width": 1280, "height": 900}
MOBILE_VIEWPORT = {"width": 390, "height": 844}
LANDSCAPE_VIEWPORT = {"width": 844, "height": 390}
SMALL_LANDSCAPE_VIEWPORT = {"width": 568, "height": 320}

# Screen-space centre of a country's drawn shape, in the map's world group
# (before the camera transform, which every projection switch resets).
COUNTRY_X_JS = """(name) => {
    const path = [...document.querySelectorAll("path.country")].find((p) => p.__data__.properties.name === name);
    const box = path.getBBox();
    return box.x + box.width / 2;
}"""

# Where countries sit on screen, every transform included: a mirrored map and
# a turned one put them in different places, which getBBox would not show.
SCREEN_CENTRES_JS = """(names) => Object.fromEntries(names.map((name) => {
    const path = [...document.querySelectorAll("path.country")].find((p) => p.__data__.properties.name === name);
    const box = path.getBoundingClientRect();
    return [name, { x: box.x + box.width / 2, y: box.y + box.height / 2 }];
}))"""

CAMERA_JS = "() => document.querySelector('g.viewport').getAttribute('transform') || ''"


def settle(page):
    page.wait_for_function("() => !window.__app.isAnimating")
    page.wait_for_timeout(150)


def open_app(page):
    page.goto(BASE_URL)
    page.wait_for_selector("path.country")
    settle(page)


def modal_open(page):
    return page.is_visible("#help-modal")


def switch(page, proj_id):
    page.click(f'.proj-btn[data-proj-id="{proj_id}"]')
    settle(page)


def view(page, preset_id):
    page.click(f'.recenter-btn[data-preset-id="{preset_id}"]')
    settle(page)


def active_view(page):
    return page.evaluate("() => document.querySelector('.recenter-btn.active')?.dataset.presetId")


def tour_open(page):
    return page.is_visible("#tour")


def tour_seen(page):
    return page.evaluate("() => localStorage.getItem('mapProjektorTourSeen')") == "1"


# The box an element takes at rest, its CSS transform (the info bar's peek) left out.
REST_BOX_JS = """(selector) => {
    const el = document.querySelector(selector);
    const box = el.getBoundingClientRect();
    const lifted = new DOMMatrixReadOnly(getComputedStyle(el).transform).m42;
    return { x: box.x, y: box.y - lifted, width: box.width, height: box.height };
}"""
PEEK_LIFT = 84  # PEEK_LIFT in static/js/ui/info-card.js


def spotlight_covers(page, selector):
    """The spotlight frames the step's control: same box, give or take its
    padding. Over the info bar it also takes in the height the bar's peek
    rises through."""
    target = page.evaluate(REST_BOX_JS, selector)
    spot = page.locator("#tour-spotlight").bounding_box()
    if selector == "#info-panel":
        target = {**target, "y": target["y"] - PEEK_LIFT, "height": target["height"] + PEEK_LIFT}
    return all(abs(spot[k] - target[k]) <= 12 for k in ("x", "y", "width", "height"))


def bubble_on_screen(page):
    box = page.locator("#tour-bubble").bounding_box()
    size = page.viewport_size
    return box["x"] >= 0 and box["y"] >= 0 and box["x"] + box["width"] <= size["width"] and box["y"] + box["height"] <= size["height"]


TOUR_TARGETS = ['.proj-btn[data-proj-id="mercator"]', '.proj-btn[data-proj-id="equalEarth"]',
                "#recenter-panel", "#map-tools", "#info-panel", "#language-toggle-btn", "#zoom-controls"]
# The tour opens on a demonstration: its first steps switch the projection themselves.
TOUR_SHOWS = ["mercator", "equalEarth"]
PROJECTION_JS = "() => window.__app.currentProjectionId"


def assert_south_up(page, where):
    """South at the top by turning the map, as on the IBGE and McArthur maps:
    Africa lies left of Brazil. To the right, the world is a mirror image."""
    at = page.evaluate(SCREEN_CENTRES_JS, ["Brazil", "Argentina", "Nigeria"])
    assert at["Argentina"]["y"] < at["Brazil"]["y"], f"{where}: south should be at the top, got {at}"
    assert at["Nigeria"]["x"] < at["Brazil"]["x"], f"{where}: Africa should be left of Brazil, got {at}"


# ---------------------------------------------------------------- scenarios
# Each takes a page on a freshly loaded app (welcome modal open) and asserts.
# Every scenario but the onboarding ones starts with the tour marked as seen
# (see main), so closing the modal leaves the app free to click.

def welcome_modal(page):
    assert modal_open(page), "welcome modal should open on launch"
    page.click("#help-modal-close")
    assert not modal_open(page), "✕ should close the modal"
    open_app(page)
    page.click("#help-modal-cta")
    assert not modal_open(page), "Got it should close the modal"
    open_app(page)
    page.keyboard.press("Escape")
    assert not modal_open(page), "Esc should close the modal"
    open_app(page)
    page.mouse.click(5, 5)  # the backdrop, outside the dialog
    assert not modal_open(page), "a backdrop click should close the modal"


def onboarding_tour(page):
    assert not tour_open(page), "the tour should wait for the welcome modal to close"
    page.click("#help-modal-cta")
    for index, selector in enumerate(TOUR_TARGETS):
        assert tour_open(page), f"step {index + 1} should be showing"
        if index < len(TOUR_SHOWS):
            assert not page.is_visible("#tour-bubble"), f"step {index + 1}: the bubble should step aside during the morph"
            settle(page)
            assert page.evaluate(PROJECTION_JS) == TOUR_SHOWS[index], f"step {index + 1} should show {TOUR_SHOWS[index]}"
        assert page.is_visible("#tour-bubble"), f"step {index + 1}: the bubble should show once the map is still"
        assert page.inner_text("#tour-progress") == f"{index + 1} / {len(TOUR_TARGETS)}"
        assert spotlight_covers(page, selector), f"step {index + 1} should highlight {selector}"
        assert bubble_on_screen(page), f"step {index + 1}: the bubble should fit in the window"
        last = index == len(TOUR_TARGETS) - 1
        assert page.is_visible("#tour-skip") != last, "Skip shows on every step but the last"
        page.click("#tour-next")
    assert not tour_open(page), "Done should close the tour"
    assert tour_seen(page), "a finished tour should be remembered"

    open_app(page)
    page.click("#help-modal-cta")
    assert not tour_open(page), "a seen tour should not start again by itself"
    assert page.evaluate(PROJECTION_JS) == "orthographic", "without the tour, the app stays on the globe"
    page.click("#tour-replay-btn")
    assert tour_open(page), "the ? button should replay the tour"
    page.click("#tour-skip")
    assert not tour_open(page), "Skip tutorial should close the tour"
    assert page.evaluate(PROJECTION_JS) == "mercator", "a skipped tour leaves the map where the demonstration put it"
    switch(page, "robinson")  # the app is clickable again


def onboarding_skip_and_escape(page):
    # The Escape that closes the modal must not also skip the tour it starts
    page.keyboard.press("Escape")
    assert not modal_open(page) and tour_open(page), "Esc on the modal should leave the tour open"
    assert not tour_seen(page)
    page.keyboard.press("Escape")
    assert not tour_open(page), "Esc should skip the tour"
    assert tour_seen(page), "a skipped tour should be remembered"

    page.evaluate("() => localStorage.clear()")
    open_app(page)
    page.click("#help-modal-close")
    page.click("#tour-skip")
    assert not tour_open(page) and tour_seen(page), "Skip tutorial on the first step should end the tour"


def onboarding_mobile(page):
    page.set_viewport_size(MOBILE_VIEWPORT)
    open_app(page)
    page.click("#help-modal-cta")
    drawer_open = "() => document.getElementById('sidebar').classList.contains('open')"
    for index, selector in enumerate(TOUR_TARGETS):
        settle(page)
        page.wait_for_timeout(350)  # the drawer's slide, after which the bubble is placed again
        assert page.evaluate(drawer_open) == (index == 2), f"step {index + 1}: drawer open only for the views step"
        if index < len(TOUR_SHOWS):
            # The projection buttons are in the closed drawer: the map is shown instead
            assert page.evaluate(PROJECTION_JS) == TOUR_SHOWS[index], f"step {index + 1} should show {TOUR_SHOWS[index]}"
            assert not page.is_visible("#tour-spotlight"), f"step {index + 1}: nothing to highlight with the drawer closed"
            assert page.evaluate("() => window.scrollX") == 0, f"step {index + 1} should not scroll the page sideways"
        else:
            assert spotlight_covers(page, selector), f"step {index + 1} should highlight {selector}"
        assert bubble_on_screen(page), f"step {index + 1}: the bubble should fit in the window"
        page.click("#tour-next")
    assert not tour_open(page) and not page.evaluate(drawer_open)


def view_survives_switch(page):
    page.keyboard.press("Escape")
    # China's box centre shifts ~15px between projections because its shape
    # changes, so the check is "still near the middle", not "didn't move": a
    # view lost in the morph puts it a few hundred pixels off-centre.
    middle = page.evaluate("() => document.getElementById('map-svg').viewBox.baseVal.width / 2")
    view(page, "china")
    before = page.evaluate(COUNTRY_X_JS, "China")
    switch(page, "robinson")
    after = page.evaluate(COUNTRY_X_JS, "China")
    assert active_view(page) == "china", f"view should survive the switch, got {active_view(page)}"
    for label, x in (("before", before), ("after", after)):
        assert abs(x - middle) < 40, f"China {label} the switch is {x - middle:.0f}px off the middle"

    view(page, "southAmericaFlipped")
    switch(page, "mollweide")
    assert active_view(page) == "southAmericaFlipped", "upside-down view should survive the switch"

    view(page, "china")
    switch(page, "albers")
    assert active_view(page) == "world", "Albers should ease back to Europe-centered"


def africa_view(page):
    page.keyboard.press("Escape")
    europe_x = page.evaluate(COUNTRY_X_JS, "Nigeria")
    view(page, "africa")
    africa_x = page.evaluate(COUNTRY_X_JS, "Nigeria")
    assert africa_x < europe_x, f"Nigeria should move left ({europe_x:.0f} → {africa_x:.0f})"


def south_up_view(page):
    """The Brazil view is turned the same way on every projection that takes a view."""
    ids = page.evaluate("() => __app.PROJECTIONS.filter((p) => p.recenterable).map((p) => p.id)")
    for proj_id in ids:
        page.goto(f"{BASE_URL}#p={proj_id}&v=southAmericaFlipped")
        page.reload()  # a hash-only goto stays on the same document
        page.wait_for_selector("path.country", state="attached")
        settle(page)
        assert page.evaluate(PROJECTION_JS) == proj_id
        assert_south_up(page, proj_id)


def south_up_note(page):
    """The note explaining the south-up map is there whenever the map is turned,
    and a closed one stays closed until the view is chosen again."""
    page.keyboard.press("Escape")
    note = page.locator("#south-up-note")
    assert note.is_hidden(), "the note shows on a north-up map"
    view(page, "southAmericaFlipped")
    assert note.is_visible(), "the Brazil view opened without its note"

    box = page.locator("#map-svg").bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 40, y, steps=4)
    page.mouse.up()
    assert note.is_visible(), "dragging the globe, still south up, took the note away"

    page.click("#south-up-note-close")
    assert note.is_hidden(), "✕ left the note open"
    switch(page, "robinson")
    assert note.is_hidden(), "a projection switch reopened a closed note"

    view(page, "africa")
    view(page, "southAmericaFlipped")
    assert note.is_visible(), "choosing the view again did not bring the note back"
    view(page, "africa")
    assert note.is_hidden(), "the note outlived the south-up map"

    page.goto(f"{BASE_URL}#p=robinson&v=southAmericaFlipped")
    page.reload()
    page.wait_for_selector("path.country", state="attached")
    settle(page)
    assert note.is_visible(), "a shared link opened the Brazil view without its note"


def globe_drag_follows_pointer(page):
    """The globe turns the way it is pulled, south-up view included, and a
    drag leaves that view's south at the top."""
    page.keyboard.press("Escape")
    box = page.locator("#map-svg").bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    for preset in ("america", "southAmericaFlipped"):
        for dx, dy in ((60, 0), (-60, 0), (0, 60), (0, -60)):
            view(page, preset)  # a drag detaches the view: start each one from it
            before = page.evaluate(SCREEN_CENTRES_JS, ["Brazil", "Argentina"])
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x + dx, y + dy, steps=6)
            page.mouse.up()
            after = page.evaluate(SCREEN_CENTRES_JS, ["Brazil", "Argentina"])
            moved = sum((after["Brazil"][axis] - before["Brazil"][axis]) * pull for axis, pull in (("x", dx), ("y", dy)))
            went = f"{preset}: pulled by {(dx, dy)}, went from {before} to {after}"
            assert moved > 0, went
            # A drag that set the globe north up again could still pass the line above
            south_up = [at["Argentina"]["y"] < at["Brazil"]["y"] for at in (before, after)]
            assert south_up == [preset == "southAmericaFlipped"] * 2, went
    assert_south_up(page, "after a drag")
    switch(page, "robinson")
    assert_south_up(page, "on a flat map after a drag")


def polar_route_and_south_up(page):
    page.keyboard.press("Escape")
    switch(page, "mercator")
    switch(page, "polarNorth")
    assert page.evaluate("() => __app.currentProjectionId") == "polarNorth"
    switch(page, "mercator")
    view(page, "southAmericaFlipped")
    assert_south_up(page, "after the sweep")


def shared_link(page):
    """A link opens the app on its projection and view, without the welcome
    modal, and the address bar then follows the map."""
    page.keyboard.press("Escape")
    assert page.evaluate("() => location.hash") == "", "a plain visit should keep a bare URL"
    page.goto(f"{BASE_URL}#p=mercator&v=southAmericaFlipped")
    page.reload()  # a hash-only goto stays on the same document
    page.wait_for_selector("path.country")
    settle(page)
    assert not modal_open(page), "a shared link should skip the welcome modal"
    assert page.evaluate("() => __app.currentProjectionId") == "mercator"
    assert active_view(page) == "southAmericaFlipped"
    assert_south_up(page, "the linked view")

    history = page.evaluate("() => history.length")
    switch(page, "robinson")
    assert page.evaluate("() => location.hash") == "#p=robinson&v=southAmericaFlipped"
    view(page, "china")
    assert page.evaluate("() => location.hash") == "#p=robinson&v=china"
    assert page.evaluate("() => history.length") == history, "following the map should not add history entries"


NET_STATE_JS = """() => ({ pieces: document.querySelectorAll(".polyhedral-net g").length,
                          facets: document.querySelectorAll(".polyhedral-facets canvas").length,
                          opacity: document.querySelector("g.world").style.opacity })"""
CLEAN = {"pieces": 0, "facets": 0, "opacity": ""}


def polyhedral_route(page):
    """Dymaxion folds out of the globe: first the sphere facets into the
    closed solid (a canvas), then the net of faces stands in for the map, and
    at the end both are gone, the real map fully shown. A click meanwhile is
    ignored like one during a morph, and the ways back work, to a flat map
    and to the globe itself."""
    page.keyboard.press("Escape")
    switch(page, "mercator")
    page.click('.proj-btn[data-proj-id="dymaxion"]')
    page.click('.proj-btn[data-proj-id="robinson"]')  # mid-route: ignored
    page.wait_for_function("() => document.querySelectorAll('.polyhedral-facets canvas').length > 0", timeout=5000)
    # The net waits, hidden, under the facets and shows only once they are gone: never both
    assert page.evaluate("() => document.querySelector('.polyhedral-net').style.opacity") == "0", "the net shows while the facets still play"
    page.wait_for_function("() => document.querySelectorAll('.polyhedral-facets canvas').length === 0", timeout=5000)
    state = page.evaluate(NET_STATE_JS)
    assert state["pieces"] == 24, "the net has Dymaxion's 24 faces"
    assert page.evaluate("() => document.querySelector('.polyhedral-net').style.opacity") == "", "the net should show once the facets hand over"
    settle(page)
    assert page.evaluate(PROJECTION_JS) == "dymaxion"
    assert page.evaluate(NET_STATE_JS) == CLEAN, "the route should leave no trace"
    for target in ("polarNorth", "orthographic"):
        page.click(f'.proj-btn[data-proj-id="{target}"]' if target != "orthographic" else '.proj-btn[data-proj-id="orthographic"]')
        page.wait_for_function("() => document.querySelectorAll('.polyhedral-facets canvas').length > 0", timeout=8000)
        settle(page)
        assert page.evaluate(PROJECTION_JS) == target
        assert page.evaluate(NET_STATE_JS) == CLEAN, f"leaving for {target} should leave no trace"
        switch(page, "dymaxion")


def polyhedral_route_cleans_up_on_failure(page):
    """A route that throws midway (the map image failing to decode) must not
    strand its layers: no net or canvas over the next projection, the map
    visible, the UI unlocked. Both directions, since each hides different things."""
    page.keyboard.press("Escape")
    switch(page, "mercator")
    # The route is meant to throw here and nothing catches a failed transition
    # (it surfaces in the console, which is right for a real bug): this one is expected
    page.evaluate("() => addEventListener('unhandledrejection', (e) => e.preventDefault())")
    page.evaluate("() => { window.__decode = HTMLImageElement.prototype.decode; HTMLImageElement.prototype.decode = () => Promise.reject(new Error('decode failed')); }")
    page.click('.proj-btn[data-proj-id="dymaxion"]')
    page.wait_for_function("() => !window.__app.isAnimating", timeout=10000)
    assert page.evaluate(NET_STATE_JS) == CLEAN, "a failed route into Dymaxion left layers behind"

    page.evaluate("() => { HTMLImageElement.prototype.decode = window.__decode; }")
    switch(page, "dymaxion")  # the failed route never set it: land there for real
    page.evaluate("() => { HTMLImageElement.prototype.decode = () => Promise.reject(new Error('decode failed')); }")
    page.click('.proj-btn[data-proj-id="mercator"]')
    page.wait_for_function("() => !window.__app.isAnimating", timeout=10000)
    assert page.evaluate(NET_STATE_JS) == CLEAN, "a failed route out of Dymaxion left layers behind"
    page.evaluate("() => { HTMLImageElement.prototype.decode = window.__decode; }")


SWAP_COVERAGE_JS = """async () => {
    const world = document.querySelector("g.world");
    const seen = [];
    const until = performance.now() + 4000;
    const facets = () => document.querySelector(".polyhedral-facets");
    // The facets' opacity and the world's, while both are on screen: together
    // they must cover the backdrop fully, or the globe flickers translucent
    while (performance.now() < until) {
        const f = facets();
        const w = +(world.style.opacity === "" ? 1 : world.style.opacity);
        if (f) seen.push(1 - (1 - w) * (1 - (f.style.opacity === "" ? 1 : +f.style.opacity)));
        await new Promise((r) => requestAnimationFrame(r));
    }
    return Math.min(...seen);
}"""


def polyhedral_swap_never_thins_the_globe(page):
    """While the true globe and the facet globe trade places, the coverage
    1 - (1 - a)(1 - b) must stay at 1: fading both linearly dips to 75%."""
    page.keyboard.press("Escape")
    switch(page, "orthographic")
    page.evaluate("() => { window.__cover = (" + SWAP_COVERAGE_JS + ")(); }")
    page.click('.proj-btn[data-proj-id="dymaxion"]')
    low = page.evaluate("() => window.__cover")
    assert low > 0.99, f"the swap lets the backdrop through: coverage fell to {low:.2f}"


FACETS_JS = """async () => {
    const { buildNet } = await import('/static/js/core/polyhedral-unfold.js');
    const dymaxion = __app.PROJECTIONS.find((p) => p.id === 'dymaxion');
    const globe = __app.makeProjection(__app.PROJECTIONS.find((p) => p.globe), [0, 0]);
    const net = buildNet(__app.makeProjection(dymaxion), globe);
    const closed = new Map(net.frame(0, 0).map(({ face, matrix }) => [face, matrix]));
    const [tx, ty] = globe.translate(), k = globe.scale();

    let apart = 0, offSphere = 0, count = 0;
    const atNet = net.facetFrame(1), atGlobe = net.facetFrame(0);
    atNet.forEach(({ face, points, texture }, f) => {
        const [a, b, c, d, e, g] = closed.get(face);
        points.forEach(([x, y], i) => {
            const [u, v] = texture[i];
            apart = Math.max(apart, Math.hypot(x - (a * u + c * v + e), y - (b * u + d * v + g)));
            const [gx, gy, gz] = atGlobe[f].points[i];
            offSphere = Math.max(offSphere, Math.abs(Math.hypot(gx - tx, gy - ty, gz) - k));
        });
        count += atNet[f].triangles.length;
    });
    return { apart, offSphere, count, faces: atNet.length };
}"""


def facet_globe_matches_net(page):
    """The facets end exactly where the closed solid stands, and start on the
    globe: so the hand-over to the net, and from the true globe, shows no jump."""
    got = page.evaluate(FACETS_JS)
    assert got["faces"] == 24 and got["count"] == 24 * 36, f"facet count: {got}"
    assert got["apart"] < 1e-6, f"facets at u=1 are {got['apart']}px from the closed solid"
    assert got["offSphere"] < 1e-6, f"facets at u=0 are {got['offSphere']}px off the globe"


def camera(page):
    page.keyboard.press("Escape")
    switch(page, "mercator")
    page.mouse.move(640, 450)
    page.mouse.wheel(0, -300)
    page.wait_for_timeout(600)
    zoomed = page.evaluate(CAMERA_JS)
    assert "scale(1)" not in zoomed and zoomed, f"wheel should zoom, got {zoomed!r}"

    page.mouse.move(640, 450)
    page.mouse.down()
    page.mouse.move(540, 400, steps=5)
    page.mouse.up()
    assert page.evaluate(CAMERA_JS) != zoomed, "drag should pan"

    # The reset button went with the redesign; a projection switch is what
    # brings the camera back to the default framing now.
    switch(page, "orthographic")
    assert page.evaluate(CAMERA_JS) in ("", "translate(0,0) scale(1)"), "a switch should reset the camera"

    rot = page.evaluate("() => JSON.stringify(__app.currentRecenterRotate)")
    page.mouse.move(640, 450)
    page.mouse.down()
    page.mouse.move(740, 450, steps=5)
    page.mouse.up()
    assert page.evaluate("() => JSON.stringify(__app.currentRecenterRotate)") != rot, "globe drag should rotate"
    assert page.evaluate(CAMERA_JS) in ("", "translate(0,0) scale(1)"), "globe drag should not pan"


def tools_and_cards(page):
    page.keyboard.press("Escape")
    page.click("#grid-toggle-btn")
    assert page.locator("path.tissot").count() > 0, "grid toggle should draw Tissot circles"
    page.click("#grid-toggle-btn")
    assert page.locator("path.tissot").count() == 0, "grid toggle should clear Tissot circles"

    page.click("#compare-toggle-btn")
    page.fill("#compare-country-input", "fra")
    page.click("#compare-country-results li")
    page.click("#info-panel-toggle")
    assert page.is_visible("#compare-card") and page.is_visible("#info-panel-content"), "compare card and info panel open together"
    assert page.locator("#compare-country-list li").count() == 1, "opening info must keep the compared countries"
    compare_box = page.locator("#compare-card").bounding_box()
    panel_box = page.locator("#info-panel").bounding_box()
    assert panel_box["y"] >= compare_box["y"] + compare_box["height"], "the info panel should sit below the compare card"
    page.click("#compare-card-close")
    assert not page.is_visible("#compare-card") and page.is_visible("#info-panel-content")
    page.click("#info-panel-close")
    assert not page.is_visible("#info-panel")


# Screen centre of a country as the map draws it.
COUNTRY_BOX_JS = """(name) => {
    const path = [...document.querySelectorAll("path.country")].find((p) => p.__data__.properties.name === name);
    const box = path.getBoundingClientRect();
    return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
}"""

# Screen box of the first compared country: centre and size.
COMPARE_BOX_JS = """() => {
    const box = document.querySelector(".compare-highlight").getBoundingClientRect();
    return { x: box.x + box.width / 2, y: box.y + box.height / 2, width: box.width, height: box.height };
}"""


def country_drag(page):
    """A compared country is moved on the sphere, not on the screen: dragged
    from the Arctic to the equator of a Mercator map it shrinks. It stays at
    that place on Earth through a view change and goes back home when the
    projection changes."""
    page.keyboard.press("Escape")
    switch(page, "mercator")
    page.click("#compare-toggle-btn")
    page.click("#compare-country-input")
    assert page.is_visible("#compare-country-results"), "focusing the field should list the countries"
    page.mouse.click(640, 450)
    assert not page.is_visible("#compare-country-results"), "a click outside the picker should close the list"
    page.fill("#compare-country-input", "greenl")
    page.click("#compare-country-results li")
    home = page.evaluate(COMPARE_BOX_JS)
    svg = page.locator("#map-svg").bounding_box()
    middle = (svg["x"] + svg["width"] / 2, svg["y"] + svg["height"] / 2)

    page.mouse.move(home["x"], home["y"])
    page.mouse.down()
    page.mouse.move(*middle, steps=10)
    page.mouse.up()
    moved = page.evaluate(COMPARE_BOX_JS)
    assert abs(moved["x"] - middle[0]) < 60 and abs(moved["y"] - middle[1]) < 60, "the country should follow the pointer"
    assert moved["height"] < home["height"] / 2, (
        f"Greenland should shrink towards the equator on Mercator: {home['height']:.0f}px -> {moved['height']:.0f}px")
    assert page.evaluate(CAMERA_JS) in ("", "translate(0,0) scale(1)"), "dragging a country should not pan the map"

    # Drawn under another projection than the map's, it changes shape but
    # stays where it was dragged to.
    page.select_option("#compare-projection-select", "gallPeters")
    other = page.evaluate(COMPARE_BOX_JS)
    assert abs(other["height"] - moved["height"]) > 5, "the chosen projection should redraw the country"
    assert abs(other["x"] - middle[0]) < 60 and abs(other["y"] - middle[1]) < 60, "the redrawn country should stay in place"
    page.select_option("#compare-projection-select", "")
    assert page.evaluate(COMPARE_BOX_JS) == moved, "back to the map's projection, the country is drawn as before"

    view(page, "africa")
    kept = page.evaluate(COMPARE_BOX_JS)
    assert kept["height"] < home["height"] / 2, "the country should keep its place on Earth through a view change"

    switch(page, "robinson")
    back = page.evaluate(COMPARE_BOX_JS)
    greenland = page.evaluate(COUNTRY_BOX_JS, "Greenland")
    assert abs(back["x"] - greenland["x"]) < 2 and abs(back["y"] - greenland["y"]) < 2, (
        "a projection switch should send the country back home")


def ui_rebuild(page):
    """The UI builders are idempotent: re-rendering for a language change
    leaves the same text, the same number of nodes and the same active
    buttons, with a non-default view and a compared country in place."""
    page.keyboard.press("Escape")
    view(page, "china")
    page.click("#compare-toggle-btn")
    page.fill("#compare-country-input", "fra")
    page.click("#compare-country-results li")
    snapshot = """() => [document.body.innerText, document.body.getElementsByTagName("*").length,
        [...document.querySelectorAll(".active")].map((el) => el.id || el.dataset.presetId || el.dataset.projId).join(","),
        document.getElementById("compare-projection-select").value]"""
    before = page.evaluate(snapshot)
    page.evaluate("() => { window.__app.rebuildUI(); window.__app.rebuildUI(); }")
    after = page.evaluate(snapshot)
    for label, a, b in zip(("text", "node count", "active buttons", "compare projection"), before, after):
        assert a == b, f"{label} changed after rebuildUI: {a!r} -> {b!r}"
    # Switching to the language already shown is the same no-op re-render
    page.evaluate("() => window.__app.setLanguage('en')")
    after = page.evaluate(snapshot)
    for label, a, b in zip(("text", "node count", "active buttons", "compare projection"), before, after):
        assert a == b, f"{label} changed after setLanguage('en'): {a!r} -> {b!r}"


def projection_title_pinned(page):
    """The list's title stays in view however far down the list is scrolled."""
    page.keyboard.press("Escape")
    title = "#projection-list > .section-title"
    before = page.locator(title).bounding_box()
    page.evaluate("() => { const list = document.getElementById('projection-list'); list.scrollTop = list.scrollHeight; }")
    after = page.locator(title).bounding_box()
    assert page.evaluate("() => document.getElementById('projection-list').scrollTop") > 0, "the list should scroll at this size"
    assert abs(before["y"] - after["y"]) < 2, f"the title moved: {before['y']} -> {after['y']}"


def language_choice(page):
    """The toolbar card and the welcome dropdown change every text, country
    names included, and the choice survives a reload."""
    assert page.input_value("#welcome-language-select") == "en"
    page.select_option("#welcome-language-select", "fr")
    page.wait_for_function("() => document.documentElement.lang === 'fr'")
    assert page.inner_text("#help-modal-title") == "Bienvenue sur Map Projektor !"
    page.keyboard.press("Escape")
    page.click("#compare-toggle-btn")
    page.fill("#compare-country-input", "allem")
    assert page.inner_text("#compare-country-results li") == "Allemagne", "search by the translated name"
    page.fill("#compare-country-input", "germany")
    assert page.inner_text("#compare-country-results li") == "Allemagne", "search by the English name too"
    page.click("#compare-country-results li")
    assert page.inner_text(".compare-country-name") == "Allemagne"
    page.click("#language-toggle-btn")
    page.click('.language-option[data-lang="en"]')
    page.wait_for_function("() => document.documentElement.lang === 'en'")
    assert page.inner_text(".compare-country-name") == "Germany", "a picked country follows the language"
    page.click('.language-option[data-lang="fr"]')
    page.wait_for_function("() => document.documentElement.lang === 'fr'")
    open_app(page)
    assert page.input_value("#welcome-language-select") == "fr", "the choice should survive a reload"
    assert page.inner_text("#help-modal-cta") == "C'est parti !"
    page.select_option("#welcome-language-select", "ar")
    page.wait_for_function("() => document.documentElement.lang === 'ar'")
    directions = page.evaluate("""() => ["help-modal", "sidebar", "map-tools"].map((id) => getComputedStyle(document.getElementById(id)).direction)""")
    assert directions == ["rtl", "rtl", "ltr"], f"text right to left, the page's layout kept: {directions}"
    assert page.locator("#sidebar").bounding_box()["x"] == 0, "the sidebar stays on the left"
    page.evaluate("() => localStorage.removeItem('mapProjektorLanguage')")


PANEL_STATE_JS = """() => {
  const panel = document.getElementById("info-panel");
  const map = document.getElementById("map-container").getBoundingClientRect();
  const tools = document.getElementById("map-tools").getBoundingClientRect();
  const box = panel.getBoundingClientRect();
  return {
    shown: !panel.hidden, open: panel.classList.contains("expanded"),
    name: document.getElementById("info-panel-name").textContent,
    mapHeight: map.height, toolsInMap: tools.bottom <= map.bottom,
    panelInWindow: box.bottom <= innerHeight + 1 && box.right <= innerWidth + 1,
    clearOfTools: box.right <= tools.left || box.top >= tools.bottom,
  };
}"""


def info_panel(page):
    """The bottom info panel: folded at first, hidden and brought back by the
    i button, unfolded by its chevron; it follows the projection, remembers
    its state and keeps the toolbar usable on every screen."""
    page.keyboard.press("Escape")
    state = page.evaluate(PANEL_STATE_JS)
    assert state["shown"] and not state["open"], f"the panel starts folded: {state}"
    page.click("#info-toggle-btn")
    hidden = page.evaluate(PANEL_STATE_JS)
    assert not hidden["shown"] and hidden["mapHeight"] > state["mapHeight"], "the i button hides the whole panel"
    page.click("#info-toggle-btn")
    back = page.evaluate(PANEL_STATE_JS)
    assert back["shown"] and not back["open"], "the i button brings the bar back"
    page.click("#info-panel-toggle")
    opened = page.evaluate(PANEL_STATE_JS)
    assert opened["open"] and opened["toolsInMap"], "the open panel must leave the toolbar whole"
    switch(page, "mercator")
    assert page.evaluate(PANEL_STATE_JS)["name"] == "Mercator", "the panel follows the projection"
    open_app(page)
    assert page.evaluate(PANEL_STATE_JS)["open"], "the open state should survive a reload"
    for viewport in (MOBILE_VIEWPORT, LANDSCAPE_VIEWPORT):
        page.set_viewport_size(viewport)
        page.wait_for_timeout(300)
        phone = page.evaluate(PANEL_STATE_JS)
        assert phone["panelInWindow"] and phone["toolsInMap"], f"{viewport}: {phone}"
        assert viewport is MOBILE_VIEWPORT or phone["clearOfTools"], "on its side, the panel covers the toolbar"


def info_panel_wikipedia(page):
    """The book beside the projection's name links to its Wikipedia article,
    in the interface language, and opens it in a new tab without handing it
    the app's window."""
    # Answered locally: the test checks where the link goes, not Wikipedia.
    page.context.route("https://*.wikipedia.org/**", lambda route: route.fulfill(body="article"))
    page.keyboard.press("Escape")
    link = "#info-panel-wikipedia"
    assert page.get_attribute(link, "href") == "https://en.wikipedia.org/wiki/Orthographic_map_projection"
    switch(page, "mercator")
    assert page.get_attribute(link, "href") == "https://en.wikipedia.org/wiki/Mercator_projection", "the link follows the projection"
    page.click("#language-toggle-btn")
    page.click('.language-option[data-lang="fr"]')
    page.wait_for_function("() => document.documentElement.lang === 'fr'")
    assert page.get_attribute(link, "href") == "https://fr.wikipedia.org/wiki/Projection_de_Mercator", "the link follows the language"
    assert page.get_attribute(link, "title") == "En savoir plus sur Wikipédia"
    page.keyboard.press("Escape")  # the language card
    with page.context.expect_page() as tab:
        page.click(link)
    article = tab.value
    article.wait_for_load_state()
    assert article.url == "https://fr.wikipedia.org/wiki/Projection_de_Mercator", "the article opens in a new tab"
    assert article.evaluate("() => window.opener") is None, "the article gets no handle on the app"
    assert page.evaluate("() => __app.currentProjectionId") == "mercator", "the app stays where it was"


def info_panel_tissot(page):
    """The pill beside "Distorts" and the toolbar's # button are one switch:
    either turns the circles on, both show it, and the pill keeps its state
    when the panel is rebuilt for another projection."""
    page.keyboard.press("Escape")
    page.click("#info-panel-toggle")
    pill = "#info-tissot-btn"
    assert page.get_attribute(pill, "aria-pressed") == "false"
    page.click(pill)
    assert page.locator("path.tissot").count() > 0, "the pill should draw the circles"
    assert page.get_attribute("#grid-toggle-btn", "aria-pressed") == "true", "the toolbar button should follow the pill"
    switch(page, "mercator")
    assert page.get_attribute(pill, "aria-pressed") == "true", "the rebuilt pill should still say the circles are on"
    page.click("#grid-toggle-btn")
    assert page.locator("path.tissot").count() == 0, "the toolbar button should clear the circles"
    assert page.get_attribute(pill, "aria-pressed") == "false", "the pill should follow the toolbar button"


PEEK_JS = """() => {
    const panel = document.getElementById("info-panel");
    const bubble = document.getElementById("tour-bubble").getBoundingClientRect();
    return { peeking: panel.classList.contains("nudge"),
             columns: getComputedStyle(document.getElementById("info-panel-content")).display,
             barTop: panel.getBoundingClientRect().top, bubbleBottom: bubble.bottom,
             mapHeight: document.getElementById("map-svg").getBoundingClientRect().height };
}"""


def info_panel_tour(page):
    """The tour has a step on the info bar, which comes back if it was
    closed and peeks at its columns to show that it rises and what it holds,
    without resizing the map, covering the bubble or changing the bar's state."""
    page.keyboard.press("Escape")
    page.click("#info-panel-close")
    assert not page.evaluate(PANEL_STATE_JS)["shown"]
    page.click("#tour-replay-btn")
    while page.inner_text("#tour-title") != "The story of each map":
        settle(page)
        page.click("#tour-next")
    assert page.evaluate(PANEL_STATE_JS)["shown"], "the tour brings the bar back to point at it"
    assert not page.is_hidden("#tour-spotlight"), "the spotlight should be on the bar"
    start = page.evaluate(PEEK_JS)
    page.wait_for_timeout(1100)  # the hold at the top of the peek
    top = page.evaluate(PEEK_JS)
    assert top["peeking"] and top["columns"] != "none", f"the bar should show its columns: {top}"
    assert top["barTop"] < start["barTop"] - 40, f"the bar should rise: {start['barTop']} -> {top['barTop']}"
    assert top["bubbleBottom"] <= top["barTop"], f"the risen bar should stay clear of the bubble: {top}"
    assert top["mapHeight"] == start["mapHeight"], "the peek must not resize the map"
    page.wait_for_timeout(1700)
    end = page.evaluate(PEEK_JS)
    assert not end["peeking"] and end["columns"] == "none", f"the bar folds back: {end}"
    assert page.evaluate("() => localStorage.getItem('mapProjektorInfoPanel')") == "folded", "the peek leaves the bar folded"


def mobile_drawer(page):
    page.set_viewport_size(MOBILE_VIEWPORT)
    open_app(page)
    page.keyboard.press("Escape")
    page.click("#sidebar-toggle")
    assert page.evaluate("() => document.getElementById('sidebar').classList.contains('open')"), "drawer should open"
    page.click("#sidebar-toggle")
    assert not page.evaluate("() => document.getElementById('sidebar').classList.contains('open')"), "drawer should close"


def map_fits_window(page):
    """The drawing has the size of the map's container, and the globe fills its height."""
    sizes = page.evaluate("""() => {
        const { width, height } = document.getElementById("map-svg").viewBox.baseVal;
        const { clientWidth, clientHeight } = document.getElementById("map-container");
        return { width, height, clientWidth, clientHeight, sphere: document.querySelector(".globe-sphere").getBBox().height };
    }""")
    assert (sizes["width"], sizes["height"]) == (sizes["clientWidth"], sizes["clientHeight"]), f"the drawing should follow its container: {sizes}"
    return sizes


def inside_window(page, selector):
    box = page.locator(selector).bounding_box()
    size = page.viewport_size
    return box["x"] >= 0 and box["y"] >= 0 and box["x"] + box["width"] <= size["width"] and box["y"] + box["height"] <= size["height"]


def phone_turns(page):
    """Turning the phone redraws the map at the new size, with what is on it:
    the distortion grid and a compared country stay where they belong. A turn
    during a morph waits for its end."""
    page.set_viewport_size(MOBILE_VIEWPORT)
    open_app(page)
    page.keyboard.press("Escape")
    map_fits_window(page)
    page.click("#grid-toggle-btn")
    page.click("#compare-toggle-btn")
    page.fill("#compare-country-input", "fra")
    page.click("#compare-country-results li")
    tissot = page.evaluate("() => document.querySelector('path.tissot-graticule').getAttribute('d')")

    page.set_viewport_size(LANDSCAPE_VIEWPORT)
    page.wait_for_timeout(300)
    sideways = map_fits_window(page)
    assert sideways["sphere"] > sideways["height"] * 0.9, f"the globe should fill the height: {sideways}"
    assert page.evaluate("() => document.querySelector('path.tissot-graticule').getAttribute('d')") != tissot, "the grid should be redrawn"
    highlight = page.evaluate(COMPARE_BOX_JS)
    france = page.evaluate(COUNTRY_BOX_JS, "France")
    assert abs(highlight["y"] - france["y"]) < 40, "a compared country should follow the map"
    assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), "the page should not scroll sideways"
    for selector in ("#zoom-controls", "#map-tools"):
        assert inside_window(page, selector), f"{selector} should stay inside the window"

    page.click("#sidebar-toggle")
    page.wait_for_timeout(350)
    assert inside_window(page, "#sidebar"), "the drawer should stay inside the window"
    page.click('.proj-btn[data-proj-id="robinson"]')
    page.set_viewport_size(MOBILE_VIEWPORT)
    settle(page)
    page.wait_for_timeout(300)
    map_fits_window(page)
    assert page.evaluate(PROJECTION_JS) == "robinson", "the morph should finish despite the turn"

    # The south-up map has to follow the new height too
    page.evaluate("() => document.querySelector('.recenter-btn[data-preset-id=\"southAmericaFlipped\"]').click()")
    settle(page)
    page.set_viewport_size(LANDSCAPE_VIEWPORT)
    page.wait_for_timeout(300)
    box = page.evaluate("""() => {
        const world = document.querySelector("g.world").getBoundingClientRect();
        const { top, height } = document.getElementById("map-svg").getBoundingClientRect();
        return { top: world.top - top, bottom: world.bottom - top, height };
    }""")
    assert box["top"] >= -2 and box["bottom"] <= box["height"] + 2, f"the upside-down map should stay in the window: {box}"


def onboarding_landscape(page):
    page.set_viewport_size(SMALL_LANDSCAPE_VIEWPORT)
    open_app(page)
    page.click("#help-modal-cta")
    for index, selector in enumerate(TOUR_TARGETS):
        settle(page)
        page.wait_for_timeout(350)  # the drawer's slide, after which the bubble is placed again
        if index >= len(TOUR_SHOWS):
            assert spotlight_covers(page, selector), f"step {index + 1} should highlight {selector}"
        assert bubble_on_screen(page), f"step {index + 1}: the bubble should fit in the window"
        page.click("#tour-next")
    assert not tour_open(page), "Done should close the tour"


ONBOARDING_SCENARIOS = [onboarding_tour, onboarding_skip_and_escape, onboarding_mobile, onboarding_landscape]
SCENARIOS = [welcome_modal, *ONBOARDING_SCENARIOS, view_survives_switch, africa_view, south_up_view, south_up_note, globe_drag_follows_pointer, polar_route_and_south_up, shared_link, facet_globe_matches_net, polyhedral_route, polyhedral_route_cleans_up_on_failure, polyhedral_swap_never_thins_the_globe, camera, tools_and_cards, country_drag, ui_rebuild, projection_title_pinned, language_choice, info_panel, info_panel_wikipedia, info_panel_tissot, info_panel_tour, mobile_drawer, phone_turns]


def main():
    failures = []
    started = time.monotonic()
    server = start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for scenario in SCENARIOS:
                page = browser.new_page(viewport=VIEWPORT)
                problems = []
                page.on("pageerror", lambda err, problems=problems: problems.append(f"page error: {err}"))
                page.on("console", lambda msg, problems=problems: problems.append(f"console: {msg.text}")
                        if msg.type in ("error", "warning") or "[i18n] missing key" in msg.text else None)
                try:
                    if scenario not in ONBOARDING_SCENARIOS:
                        skip_tour(page)
                    open_app(page)
                    scenario(page)
                except AssertionError as err:
                    problems.append(str(err))
                except Exception as err:  # a missing element or timeout fails this scenario, not the run
                    problems.append(f"{type(err).__name__}: {str(err).splitlines()[0]}")
                page.close()
                status = "ok" if not problems else "FAIL"
                print(f"  {status:4}  {scenario.__name__}")
                failures += [f"{scenario.__name__}: {p}" for p in problems]
            browser.close()
    finally:
        stop_server(server)

    print(f"\n{len(SCENARIOS)} scenarios in {time.monotonic() - started:.0f}s")
    if failures:
        print("FAILURES:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
