(() => {
    if (window.sketchWorldSceneMapLoaded) return;
    window.sketchWorldSceneMapLoaded = true;
    let drag;

    document.addEventListener("pointerdown", (event) => {
        const marker = event.target.closest("[data-entity][data-movable='1']");
        if (!marker || !event.isPrimary || event.button !== 0) return;
        const map = marker.closest("[data-scene-map]");
        if (!map || map.dataset.routeEdit) return;
        drag = {marker, map, x: event.clientX, y: event.clientY, pointer: event.pointerId,
                left: marker.style.left, top: marker.style.top, moved: false};
        marker.setPointerCapture(event.pointerId);
    });

    function coordinates(event, map) {
        const bounds = map.getBoundingClientRect();
        const fraction = (offset, size) => Math.min(1, Math.max(0, offset / size));
        return [fraction(event.clientX - bounds.left, bounds.width), fraction(event.clientY - bounds.top, bounds.height)];
    }

    document.addEventListener("click", (event) => {
        const map = event.target.closest("[data-scene-map]");
        if (!map?.dataset.routeEdit) return;
        event.preventDefault();
        event.stopImmediatePropagation();
        const [u, v] = coordinates(event, map);
        const form = map.querySelector("[data-route-click]");
        form.elements.namedItem("u").value = u.toFixed(6);
        form.elements.namedItem("v").value = v.toFixed(6);
        form.requestSubmit();
    }, true);

    document.addEventListener("pointermove", (event) => {
        if (!drag || drag.pointer !== event.pointerId) return;
        drag.moved ||= Math.hypot(event.clientX - drag.x, event.clientY - drag.y) >= 5;
        if (!drag.moved) return;
        const [u, v] = coordinates(event, drag.map);
        drag.marker.style.left = `${u * 100}%`;
        drag.marker.style.top = `${v * 100}%`;
    });

    function release(event, commit) {
        if (!drag || drag.pointer !== event.pointerId) return;
        const {marker, map, left, top, moved} = drag;
        drag = null;
        marker.style.left = left;
        marker.style.top = top;
        if (!moved || !commit) return;
        const [u, v] = coordinates(event, map);
        const form = map.querySelector("[data-scene-drop]");
        const data = {id: marker.dataset.entity, u: u.toFixed(6), v: v.toFixed(6)};
        for (const [name, value] of Object.entries(data)) form.elements.namedItem(name).value = value;
        form.requestSubmit();
        marker.addEventListener("click", (click) => click.stopImmediatePropagation(), {once: true, capture: true});
    }

    document.addEventListener("pointerup", (event) => release(event, true));
    document.addEventListener("pointercancel", (event) => release(event, false));
})();
