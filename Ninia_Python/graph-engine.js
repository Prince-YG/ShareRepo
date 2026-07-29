(() => {

    const graph = document.getElementById("canvas-graph");
    const ctx = graph.getContext("2d");

    const DEFAULT_COLOR = "#6400d7";
    const lineWidthThickness = 1;
    const dpr = window.devicePixelRatio || 1;

    let updateScheduled = false;

    const worker = new Worker("worker.js?v=" + Date.now(), {
        type: "classic"
    });

    let pythonReady = false;

    function resizeCanvas() {
        const rect = graph.getBoundingClientRect();

        graph.width = Math.round(rect.width * dpr);
        graph.height = Math.round(rect.height * dpr);

        ctx.setTransform(
            dpr,
            0,
            0,
            dpr,
            0,
            0
        );

        requestGraphUpdate();
    }

    resizeCanvas();

    window.addEventListener("resize", resizeCanvas);

    const FormulasMap = new Map();

    const visualData = {
        zoom: 800,
        centerX: 0,
        centerY: 0
    };
    
    function glog(data) {
        if (window.log) {
            window.log(data);
        } else {
            console.log(data);
        }
    }

    function GetCords() {
        const dimensions = graph.getBoundingClientRect();

        const scale = visualData.zoom / 100;

        const halfW = dimensions.width / 2 / scale;
        const halfH = dimensions.height / 2 / scale;

        return {
            left: visualData.centerX - halfW,
            right: visualData.centerX + halfW,
            top: visualData.centerY + halfH,
            bottom: visualData.centerY - halfH
        };
    }

    let pythonData = new Map([
        ["pythonPoints", new Map()],
        ["pythonLines", new Map()],
        ["pythonTexts", new Map()],
        ["pythonCircles", new Map()],
        ["pythonPolygons", new Map()],
        ["pythonImages", new Map()]
    ]);

    let pythonPoints = pythonData.get("pythonPoints");
    let pythonLines = pythonData.get("pythonLines");
    let pythonTexts = pythonData.get("pythonTexts");
    let pythonCircles = pythonData.get("pythonCircles");
    let pythonPolygons = pythonData.get("pythonPolygons");
    let pythonImages = pythonData.get("pythonImages");

    function getAllLayers() {
        const layers = new Set();

        for (const map of pythonData.values()) {
            for (const item of map.values()) {
                layers.add(item.layer || 0);
            }
        }

        return [...layers].sort((a, b) => a - b);
    }

    function drawAxes(PPUX, PPUY, data) {
        ctx.strokeStyle = "#454545";
        ctx.lineWidth = 1;

        const x = (0 - data.left) * PPUX;
        const y = data.top * PPUY;

        ctx.beginPath();

        ctx.moveTo(x, 0);
        ctx.lineTo(x, graph.clientHeight);

        ctx.moveTo(0, y);
        ctx.lineTo(graph.clientWidth, y);

        ctx.stroke();
    }

    function startClip() {
        ctx.save();

        ctx.beginPath();

        ctx.rect(
            0,
            0,
            graph.clientWidth,
            graph.clientHeight
        );

        ctx.clip();
    }

    function endClip() {
        ctx.restore();
    }

    function drawPoints(PPUX, PPUY, layer) {

        const data = GetCords();

        pythonPoints.forEach(point => {

            if ((point.layer || 0) !== layer) {
                return;
            }

            const graphRadius = point.size || 0.3;
            const pixelRadius = graphRadius * PPUX;

            if (
                point.x + graphRadius < data.left ||
                point.x - graphRadius > data.right ||
                point.y - graphRadius > data.top ||
                point.y + graphRadius < data.bottom
            ) {
                return;
            }

            const x = (point.x - data.left) * PPUX;
            const y = (data.top - point.y) * PPUY;

            ctx.fillStyle = point.color || DEFAULT_COLOR;

            ctx.beginPath();

            ctx.arc(
                x,
                y,
                pixelRadius,
                0,
                Math.PI * 2
            );

            ctx.fill();
        });
    }

    function drawLines(PPUX, PPUY, layer) {

        const data = GetCords();

        pythonLines.forEach(line => {

            if ((line.layer || 0) !== layer) {
                return;
            }

            const x1 = line.x1;
            const y1 = line.y1;

            const x2 = line.x2;
            const y2 = line.y2;

            if (
                (x1 < data.left && x2 < data.left) ||
                (x1 > data.right && x2 > data.right) ||
                (y1 < data.bottom && y2 < data.bottom) ||
                (y1 > data.top && y2 > data.top)
            ) {
                return;
            }

            ctx.strokeStyle = line.color || DEFAULT_COLOR;
            ctx.lineWidth = line.size ?? lineWidthThickness;

            ctx.beginPath();

            ctx.moveTo(
                (x1 - data.left) * PPUX,
                (data.top - y1) * PPUY
            );

            ctx.lineTo(
                (x2 - data.left) * PPUX,
                (data.top - y2) * PPUY
            );

            ctx.stroke();
        });
    }

    function drawText(PPUX, PPUY, layer) {

        const data = GetCords();

        ctx.save();

        pythonTexts.forEach(t => {

            if ((t.layer || 0) !== layer) {
                return;
            }

            const size = t.size || 14;

            const approxW =
                size * String(t.text || "").length / PPUX;

            const halfW = approxW / 2;
            const halfH = size / PPUY;

            if (
                t.x + halfW < data.left ||
                t.x - halfW > data.right ||
                t.y - halfH > data.top ||
                t.y + halfH < data.bottom
            ) {
                return;
            }

            ctx.fillStyle = t.color || DEFAULT_COLOR;

            ctx.font =
                `${size * PPUX}px Cascadia Code`;

            ctx.textAlign = "center";

            const x = (t.x - data.left) * PPUX;
            const y = (data.top - t.y) * PPUY;

            ctx.fillText(
                t.text,
                x,
                y
            );
        });

        ctx.restore();
    }

    function drawCircles(PPUX, PPUY, layer) {

        const data = GetCords();

        pythonCircles.forEach(c => {

            if ((c.layer || 0) !== layer) {
                return;
            }

            const r = c.radius || 0;

            if (
                c.x1 + r < data.left ||
                c.x1 - r > data.right ||
                c.y1 - r > data.top ||
                c.y1 + r < data.bottom
            ) {
                return;
            }

            ctx.strokeStyle = c.color || DEFAULT_COLOR;

            ctx.lineWidth =
                c.width ?? lineWidthThickness;

            ctx.beginPath();

            ctx.arc(
                (c.x1 - data.left) * PPUX,
                (data.top - c.y1) * PPUY,
                r * PPUX,
                0,
                Math.PI * 2
            );

            ctx.stroke();
        });
    }

    function drawPolygons(PPUX, PPUY, layer) {

        const data = GetCords();

        pythonPolygons.forEach(poly => {

            if ((poly.layer || 0) !== layer) {
                return;
            }

            if (!poly.points || poly.points.length === 0) {
                return;
            }

            let minX = Infinity;
            let minY = Infinity;

            let maxX = -Infinity;
            let maxY = -Infinity;

            for (const p of poly.points) {

                minX = Math.min(minX, p[0]);
                maxX = Math.max(maxX, p[0]);

                minY = Math.min(minY, p[1]);
                maxY = Math.max(maxY, p[1]);
            }

            if (
                maxX < data.left ||
                minX > data.right ||
                maxY < data.bottom ||
                minY > data.top
            ) {
                return;
            }

            ctx.strokeStyle =
                poly.color || DEFAULT_COLOR;

            ctx.lineWidth =
                poly.width ?? lineWidthThickness;

            ctx.beginPath();

            for (let i = 0; i < poly.points.length; i++) {

                const p = poly.points[i];

                const x =
                    (p[0] - data.left) * PPUX;

                const y =
                    (data.top - p[1]) * PPUY;

                if (i === 0) {
                    ctx.moveTo(x, y);
                } else {
                    ctx.lineTo(x, y);
                }
            }

            ctx.closePath();

            ctx.stroke();
        });
    }

    function drawImages(PPUX, PPUY, layer) {

        const data = GetCords();

        pythonImages.forEach(img => {

            if ((img.layer || 0) !== layer) {
                return;
            }

            if (!img.image) {
                return;
            }

            const w = img.width * PPUX;
            const h = img.height * PPUY;

            const x =
                (img.x - data.left) * PPUX;

            const y =
                (data.top - img.y) * PPUY;

            ctx.save();

            ctx.translate(x, y);
            ctx.rotate((img.angle || 0) * Math.PI / 180);

            ctx.drawImage(
                img.image,
                -w / 2,
                -h / 2,
                w,
                h
            );

            ctx.restore();
        });
    }

    function drawLayer(PPUX, PPUY, layer) {

        drawPoints(PPUX, PPUY, layer);
        drawLines(PPUX, PPUY, layer);
        drawCircles(PPUX, PPUY, layer);
        drawPolygons(PPUX, PPUY, layer);
        drawImages(PPUX, PPUY, layer);
        drawText(PPUX, PPUY, layer);
    }

    function UpdateGraph() {

        const rect = graph.getBoundingClientRect();

        const width = rect.width;
        const height = rect.height;

        const data = GetCords();

        const PPUX =
            width /
            (data.right - data.left);

        const PPUY =
            height /
            (data.top - data.bottom);

        ctx.setTransform(
            dpr,
            0,
            0,
            dpr,
            0,
            0
        );

        ctx.clearRect(
            0,
            0,
            width,
            height
        );

        startClip();

        const layers = getAllLayers();

        for (const layer of layers) {
            drawLayer(PPUX, PPUY, layer);
        }

        endClip();
    }

    function requestGraphUpdate() {

        if (updateScheduled) {
            return;
        }

        updateScheduled = true;

        requestAnimationFrame(() => {

            updateScheduled = false;

            UpdateGraph();
        });
    }

    function addPoint(id, x, y, color, size, layer) {

        pythonPoints.set(id, {
            id,
            x,
            y,
            color,
            size,
            layer: layer || 0
        });
    }

    function addLine(id, x1, y1, x2, y2, color, size, layer) {

        pythonLines.set(id, {
            id,
            x1,
            y1,
            x2,
            y2,
            color,
            size: size ?? 1,
            layer: layer || 0
        });
    }

    function addCircle(id, x, y, radius, color, size, layer) {

        pythonCircles.set(id, {
            id,
            x1: x,
            y1: y,
            radius,
            color,
            width: size,
            layer: layer || 0
        });
    }

    function addText(id, x, y, text, color, size, layer) {

        pythonTexts.set(id, {
            id,
            x,
            y,
            text,
            color,
            size,
            layer: layer || 0
        });
    }

    function addPolygon(id, points, color, size, layer) {

        pythonPolygons.set(id, {
            id,
            points,
            color,
            width: size,
            layer: layer || 0
        });
    }

    const pendingImages = new Set();

    function addImage(
        id,
        x,
        y,
        width,
        height,
        src,
        angle,
        layer
    ) {

        const img = new Image();

        pendingImages.add(id);

        img.crossOrigin = "anonymous";

        img.onload = () => {

            if (!pendingImages.has(id)) {
                return;
            }

            pythonImages.set(id, {
                id,
                x,
                y,
                width,
                height,
                image: img,
                angle: angle || 0,
                layer: layer || 0
            });

            pendingImages.delete(id);

            requestGraphUpdate();
        };

        img.src = src;
    }

    function setPoint(
        id,
        x,
        y,
        color,
        size,
        layer
    ) {

        const point = pythonPoints.get(id);

        if (!point) {
            return;
        }

        if (x !== undefined && x !== null) {
            point.x = x;
        }

        if (y !== undefined && y !== null) {
            point.y = y;
        }

        if (color !== undefined && color !== null) {
            point.color = color;
        }

        if (size !== undefined && size !== null) {
            point.size = size;
        }

        if (layer !== undefined && layer !== null) {
            point.layer = layer;
        }
    }

    function setLine(
        id,
        x1,
        y1,
        x2,
        y2,
        color,
        size,
        layer
    ) {

        const line = pythonLines.get(id);

        if (!line) {
            return;
        }

        if (x1 !== undefined && x1 !== null) {
            line.x1 = x1;
        }

        if (y1 !== undefined && y1 !== null) {
            line.y1 = y1;
        }

        if (x2 !== undefined && x2 !== null) {
            line.x2 = x2;
        }

        if (y2 !== undefined && y2 !== null) {
            line.y2 = y2;
        }

        if (color !== undefined && color !== null) {
            line.color = color;
        }

        if (size !== undefined && size !== null) {
            line.size = size;
        }

        if (layer !== undefined && layer !== null) {
            line.layer = layer;
        }
    }

    function setCircle(
        id,
        x,
        y,
        radius,
        color,
        size,
        layer
    ) {

        const c = pythonCircles.get(id);

        if (!c) {
            return;
        }

        if (x !== undefined && x !== null) {
            c.x1 = x;
        }

        if (y !== undefined && y !== null) {
            c.y1 = y;
        }

        if (radius !== undefined && radius !== null) {
            c.radius = radius;
        }

        if (color !== undefined && color !== null) {
            c.color = color;
        }

        if (size !== undefined && size !== null) {
            c.width = size;
        }

        if (layer !== undefined && layer !== null) {
            c.layer = layer;
        }
    }

    function setText(
        id,
        x,
        y,
        text,
        color,
        size,
        layer
    ) {

        const t = pythonTexts.get(id);

        if (!t) {
            return;
        }

        if (x !== undefined && x !== null) {
            t.x = x;
        }

        if (y !== undefined && y !== null) {
            t.y = y;
        }

        if (text !== undefined && text !== null) {
            t.text = text;
        }

        if (color !== undefined && color !== null) {
            t.color = color;
        }

        if (size !== undefined && size !== null) {
            t.size = size;
        }

        if (layer !== undefined && layer !== null) {
            t.layer = layer;
        }
    }

    function setPolygon(
        id,
        points,
        color,
        size,
        layer
    ) {

        const poly = pythonPolygons.get(id);

        if (!poly) {
            return;
        }

        if (points !== undefined && points !== null) {
            poly.points = points;
        }

        if (color !== undefined && color !== null) {
            poly.color = color;
        }

        if (size !== undefined && size !== null) {
            poly.width = size;
        }

        if (layer !== undefined && layer !== null) {
            poly.layer = layer;
        }
    }

    function setImage(
        id,
        x,
        y,
        width,
        height,
        src,
        angle,
        layer
    ) {

        const image = pythonImages.get(id);

        if (!image) {
            return;
        }

        if (x !== undefined && x !== null) {
            image.x = x;
        }

        if (y !== undefined && y !== null) {
            image.y = y;
        }

        if (width !== undefined && width !== null) {
            image.width = width;
        }

        if (height !== undefined && height !== null) {
            image.height = height;
        }

        if (angle !== undefined && angle !== null) {
            image.angle = angle;
        }

        if (layer !== undefined && layer !== null) {
            image.layer = layer;
        }

        if (src !== undefined && src !== null) {

            const img = new Image();

            img.crossOrigin = "anonymous";

            img.onload = () => {

                image.image = img;

                requestGraphUpdate();
            };

            img.src = src;
        }
    }

    function removePoint(id) {
        pythonPoints.delete(id);
    }

    function removeLine(id) {
        pythonLines.delete(id);
    }

    function removeCircle(id) {
        pythonCircles.delete(id);
    }

    function removeText(id) {
        pythonTexts.delete(id);
    }

    function removePolygon(id) {
        pythonPolygons.delete(id);
    }

    function removeImage(id) {

        pendingImages.delete(id);

        pythonImages.delete(id);
    }

    function clearGraph() {

        pythonPoints.clear();
        pythonLines.clear();
        pythonTexts.clear();
        pythonCircles.clear();
        pythonPolygons.clear();
        pythonImages.clear();

        pendingImages.clear();

        requestGraphUpdate();
    }

    graph.addEventListener(
        "wheel",
        e => {

            e.preventDefault();

            const rect =
                graph.getBoundingClientRect();

            const mouseX =
                e.clientX - rect.left;

            const mouseY =
                e.clientY - rect.top;

            const factor =
                e.deltaY < 0
                    ? 1.1
                    : 1 / 1.1;

            const prevZoom =
                visualData.zoom;

            const prevScale =
                prevZoom / 100;

            const worldX =
                visualData.centerX +
                (mouseX - rect.width / 2) /
                prevScale;

            const worldY =
                visualData.centerY -
                (mouseY - rect.height / 2) /
                prevScale;

            visualData.zoom *= factor;

            visualData.zoom =
                Math.max(1, visualData.zoom);

            const newScale =
                visualData.zoom / 100;

            visualData.centerX =
                worldX -
                (mouseX - rect.width / 2) /
                newScale;

            visualData.centerY =
                worldY +
                (mouseY - rect.height / 2) /
                newScale;

            requestGraphUpdate();
        },
        {
            passive: false
        }
    );

    function changeZoom(factor) {

        visualData.zoom *= factor;

        visualData.zoom =
            Math.max(1, visualData.zoom);

        requestGraphUpdate();
    }

    function resetView() {

        visualData.zoom = 800;

        visualData.centerX = 0;
        visualData.centerY = 0;

        requestGraphUpdate();
    }

    document
        .getElementById("zoom-in-btn")
        ?.addEventListener(
            "click",
            () => changeZoom(1.1)
        );

    document
        .getElementById("zoom-out-btn")
        ?.addEventListener(
            "click",
            () => changeZoom(1 / 1.1)
        );

    document
        .getElementById("home-btn")
        ?.addEventListener(
            "click",
            resetView
        );

    let MouseClicked = false;

    let mouseSendScheduled = false;

    let latestMouseEvent = null;

    function sendMouseMovement(x, y, clicked) {

        worker.postMessage({
            type: "mouseMovement",
            data: {
                x,
                y,
                clicked
            }
        });
    }

    function sendMouseMovementFromEvent(event, clicked) {

        latestMouseEvent = {
            event,
            clicked
        };

        if (mouseSendScheduled) {
            return;
        }

        mouseSendScheduled = true;

        requestAnimationFrame(() => {

            mouseSendScheduled = false;

            if (!latestMouseEvent) {
                return;
            }

            const {
                event,
                clicked
            } = latestMouseEvent;

            const rect =
                graph.getBoundingClientRect();

            const mouseX =
                event.clientX - rect.left;

            const mouseY =
                event.clientY - rect.top;

            const data = GetCords();

            const scale =
                visualData.zoom / 100;

            const worldX =
                visualData.centerX +
                (mouseX - rect.width / 2) /
                scale;

            const worldY =
                visualData.centerY -
                (mouseY - rect.height / 2) /
                scale;

            sendMouseMovement(
                worldX,
                worldY,
                clicked
            );
        });
    }

    graph.addEventListener(
        "mousedown",
        e => {

            MouseClicked = true;

            sendMouseMovementFromEvent(
                e,
                true
            );
        }
    );

    graph.addEventListener(
        "mouseup",
        e => {

            MouseClicked = false;

            sendMouseMovementFromEvent(
                e,
                false
            );
        }
    );

    graph.addEventListener(
        "mousemove",
        e => {

            MouseClicked =
                (e.buttons & 1) !== 0;

            sendMouseMovementFromEvent(
                e,
                MouseClicked
            );
        }
    );

    function sendKeyEvent(eventType, event) {

        worker.postMessage({
            type: "keyEvent",
            data: {
                eventType,
                key: event.key,
                code: event.code,
                altKey: event.altKey,
                ctrlKey: event.ctrlKey,
                shiftKey: event.shiftKey,
                metaKey: event.metaKey
            }
        });
    }

    window.addEventListener(
        "keydown",
        e => sendKeyEvent("keydown", e)
    );

    window.addEventListener(
        "keyup",
        e => sendKeyEvent("keyup", e)
    );

    function runPython(code) {

        if (!pythonReady) {

            glog(
                "Python is still loading"
            );

            return;
        }

        worker.postMessage({
            type: "run",
            code
        });
    }

    worker.onmessage = e => {

        const msg = e.data;

        if (msg.type === "batch") {

            for (const command of msg.data) {

                const data = command.data;

                switch (command.type) {

                    case "addPoint":
                        addPoint(data.id, data.x, data.y, data.color, data.size, data.layer);
                        break;

                    case "addLine":
                        addLine(data.id, data.x1, data.y1, data.x2, data.y2, data.color, data.size, data.layer);
                        break;

                    case "addCircle":
                        addCircle(data.id, data.x, data.y, data.radius, data.color, data.size, data.layer);
                        break;

                    case "addText":
                        addText(data.id, data.x, data.y, data.text, data.color, data.size, data.layer);
                        break;

                    case "addPolygon":
                        addPolygon(data.id, data.points, data.color, data.size, data.layer);
                        break;

                    case "setPoint":
                        setPoint(data.id, data.x, data.y, data.color, data.size, data.layer);
                        break;

                    case "setLine":
                        setLine(data.id, data.x1, data.y1, data.x2, data.y2, data.color, data.size, data.layer);
                        break;

                    case "setCircle":
                        setCircle(data.id, data.x, data.y, data.radius, data.color, data.size, data.layer);
                        break;

                    case "setText":
                        setText(data.id, data.x, data.y, data.text, data.color, data.size, data.layer);
                        break;

                    case "setPolygon":
                        setPolygon(data.id, data.points, data.color, data.size, data.layer);
                        break;

                    case "removePoint":
                        removePoint(data.id);
                        break;

                    case "removeLine":
                        removeLine(data.id);
                        break;

                    case "removeCircle":
                        removeCircle(data.id);
                        break;

                    case "removeText":
                        removeText(data.id);
                        break;

                    case "removePolygon":
                        removePolygon(data.id);
                        break;

                    case "removeImage":
                        removeImage(data.id);
                        break;

                    case "clear":
                        clearGraph();
                        break;

                    case "setCamera":
                        if (data.zoom !== null && data.zoom !== undefined) visualData.zoom = data.zoom;
                        if (data.x !== null && data.x !== undefined) visualData.centerX = data.x;
                        if (data.y !== null && data.y !== undefined) visualData.centerY = data.y;
                        break;
                }
            }

            requestGraphUpdate();

            return;
        }

        switch (msg.type) {

            case "ready":
                pythonReady = true;
                if (window.GraphEngine) window.GraphEngine.pythonReady = true;
                glog("Python ready");
                break;

            case "error":
                glog("PYTHON ERROR: " + msg.error);
                console.error("Python worker error:", msg.error);
                if (window.GraphEngine && window.GraphEngine.onError) {
                    window.GraphEngine.onError({
                        error: msg.error,
                        stack: msg.stack || null
                    });
                }
                break;

            case "addImage":
                addImage(msg.data.id, msg.data.x, msg.data.y, msg.data.width, msg.data.height, msg.data.src, msg.data.angle, msg.data.layer);
                requestGraphUpdate();
                break;

            case "setImage":
                setImage(msg.data.id, msg.data.x, msg.data.y, msg.data.width, msg.data.height, msg.data.src, msg.data.angle, msg.data.layer);
                requestGraphUpdate();
                break;

            case "removeImage":
                removeImage(msg.data.id);
                requestGraphUpdate();
                break;

            case "setCamera":
                if (msg.data.zoom !== null && msg.data.zoom !== undefined) visualData.zoom = msg.data.zoom;
                if (msg.data.x !== null && msg.data.x !== undefined) visualData.centerX = msg.data.x;
                if (msg.data.y !== null && msg.data.y !== undefined) visualData.centerY = msg.data.y;
                requestGraphUpdate();
                break;

            case "requestFrame":
                requestAnimationFrame(() => {
                    worker.postMessage({ type: "frame" });
                });
                break;

            case "stats":
                if (window.GraphEngine && window.GraphEngine.onStats) {
                    window.GraphEngine.onStats(msg);
                }
                break;

            case "log":
                glog(msg.data);
                if (window.GraphEngine && window.GraphEngine.onLog) {
                    window.GraphEngine.onLog(msg.data);
                }
                break;
        }
    };

    window.GraphEngine = {

        graph,
        ctx,

        visualData,
        FormulasMap,

        onStats: null,
        onLog: null,

        pythonReady: false,

        pythonPoints,
        pythonLines,
        pythonTexts,
        pythonCircles,
        pythonPolygons,
        pythonImages,

        UpdateGraph,
        requestGraphUpdate,

        addPoint,
        addLine,
        addCircle,
        addText,
        addPolygon,
        addImage,

        setPoint,
        setLine,
        setCircle,
        setText,
        setPolygon,
        setImage,

        removePoint,
        removeLine,
        removeCircle,
        removeText,
        removePolygon,
        removeImage,

        clearGraph,
        

        runPython,

        onError: null
    };

})();