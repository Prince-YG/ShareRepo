importScripts("https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js");

let pyodide;
let idCounter = 0;
let mouseData = { x: 0, y: 0, clicked: false };
let keysPressed = [];
let running = false;
let pythonBusy = false;
let frameRate = 60;
let frameInterval = 1000 / frameRate;
let deltaTime = 1 / 60;
let lastFrameTime = 0;
let fps = 0;
let fpsLastTime = 0;
let fpsFrameCount = 0;
let engineGen;
let frameRequested = false;
const messageBatch = [];
let batchScheduled = false;

function queueMessage(type, data = null) {
    messageBatch.push({ type, data });

    if (batchScheduled) {
        return;
    }

    batchScheduled = true;

    setTimeout(() => {
        batchScheduled = false;

        if (messageBatch.length === 0) {
            return;
        }

        const batch = messageBatch.splice(0, messageBatch.length);

        self.postMessage({ type: "batch", data: batch });
    }, 0);
}

function frame() {
    if (!running || pythonBusy) {
        return;
    }

    const now = performance.now();

    if (lastFrameTime === 0) {
        lastFrameTime = now;
    }

    deltaTime = Math.min((now - lastFrameTime) / 1000, 0.05);
    lastFrameTime = now;

    fpsFrameCount++;

    if (fpsLastTime === 0) {
        fpsLastTime = now;
    }

    if (now - fpsLastTime >= 1000) {
        fps = (fpsFrameCount * 1000) / (now - fpsLastTime);
        fpsFrameCount = 0;
        fpsLastTime = now;
    }

    pythonBusy = true;

    const start = performance.now();

    Promise.resolve(engineGen.next()).finally(() => {
        const elapsed = performance.now() - start;
        pythonBusy = false;

        if (running) {
            self.postMessage({ type: "requestFrame" });
        }
    });
}

async function initPyodide() {
    const url = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";

    pyodide = await loadPyodide({ indexURL: url });

    await pyodide.loadPackage("numpy");
    await pyodide.runPythonAsync(`
from pyodide.http import pyfetch
response = await pyfetch("/interperter.py?v=${Date.now()}")
data = await response.bytes()
with open("interperter.py", "wb") as f:
    f.write(data)
`);
    pyodide.runPython(`import interperter`);

    pyodide.setStdout({
        batched: msg => {
            self.postMessage({ type: "log", data: msg });
        }
    });

    pyodide.globals.set("js_addPoint", (x, y, color, size, layer) => {
        const id = idCounter++;
        queueMessage("addPoint", { id, x, y, color, size, layer });
        return id;
    });

    pyodide.globals.set("js_setPoint", (id, x, y, color, size, layer) => {
        queueMessage("setPoint", { id, x, y, color, size, layer });
    });

    pyodide.globals.set("js_addLine", (x1, y1, x2, y2, color, size, layer) => {
        const id = idCounter++;
        queueMessage("addLine", { id, x1, y1, x2, y2, color, size, layer });
        return id;
    });

    pyodide.globals.set("js_setLine", (id, x1, y1, x2, y2, color, size, layer) => {
        queueMessage("setLine", { id, x1, y1, x2, y2, color, size, layer });
    });

    pyodide.globals.set("js_addCircle", (x, y, radius, color, size, layer) => {
        const id = idCounter++;
        queueMessage("addCircle", { id, x, y, radius, color, size, layer });
        return id;
    });

    pyodide.globals.set("js_setCircle", (id, x, y, radius, color, size, layer) => {
        queueMessage("setCircle", { id, x, y, radius, color, size, layer });
    });

    pyodide.globals.set("js_addText", (x, y, text, color, size, layer) => {
        const id = idCounter++;
        queueMessage("addText", { id, x, y, text, color, size, layer });
        return id;
    });

    pyodide.globals.set("js_setText", (id, x, y, text, color, size, layer) => {
        queueMessage("setText", { id, x, y, text, color, size, layer });
    });

    pyodide.globals.set("js_addPolygon", (points, color, size, layer) => {
        const id = idCounter++;
        const jsPoints = points.toJs();
        points.destroy();
        queueMessage("addPolygon", { id, points: jsPoints, color, size, layer });
        return id;
    });

    pyodide.globals.set("js_setPolygon", (id, points, color, size, layer) => {
        let jsPoints = null;

        if (points !== undefined && points !== null) {
            jsPoints = points.toJs();
            points.destroy();
        }

        queueMessage("setPolygon", { id, points: jsPoints, color, size, layer });
    });

    pyodide.globals.set("js_clearGraph", () => {
        queueMessage("clear");
    });

    pyodide.globals.set("js_removePoint", id => {
        queueMessage("removePoint", { id });
    });

    pyodide.globals.set("js_removeLine", id => {
        queueMessage("removeLine", { id });
    });

    pyodide.globals.set("js_removeCircle", id => {
        queueMessage("removeCircle", { id });
    });

    pyodide.globals.set("js_removeText", id => {
        queueMessage("removeText", { id });
    });

    pyodide.globals.set("js_removePolygon", id => {
        queueMessage("removePolygon", { id });
    });

    pyodide.globals.set("js_getMouseData", () => {
        return JSON.stringify({ x: mouseData.x, y: mouseData.y, clicked: mouseData.clicked });
    });

    pyodide.globals.set("js_getKeyData", () => {
        return { pressed: [...keysPressed] };
    });

    pyodide.globals.set("js_getKeys", () => {
        return [...keysPressed];
    });

    pyodide.globals.set("js_isKeyPressed", key => {
        return keysPressed.includes(key);
    });

    pyodide.globals.set("js_addImage", (x, y, width, height, src, angle, layer) => {
        const id = idCounter++;
        self.postMessage({ type: "addImage", data: { id, x, y, width, height, src, angle, layer } });
        return id;
    });

    pyodide.globals.set("js_setImage", (id, x, y, width, height, src, angle, layer) => {
        self.postMessage({ type: "setImage", data: { id, x, y, width, height, src, angle, layer } });
    });

    pyodide.globals.set("js_removeImage", id => {
        self.postMessage({ type: "removeImage", data: { id } });
    });

    let cameraData = { zoom: 100, x: 0, y: 0 };

    pyodide.globals.set("js_setCamera", (zoom, x, y) => {
        cameraData.zoom = zoom !== null && zoom !== undefined ? zoom : cameraData.zoom;
        cameraData.x = x !== null && x !== undefined ? x : cameraData.x;
        cameraData.y = y !== null && y !== undefined ? y : cameraData.y;

        self.postMessage({ type: "setCamera", data: { zoom, x, y } });
    });

    pyodide.globals.set("js_getDeltaTime", () => {
        return deltaTime;
    });

    pyodide.globals.set("js_getCamera", () => {
        return JSON.stringify(cameraData);
    });

    pyodide.runPython(`
import ast
import json

def transform(source):
    tree = ast.parse(source)
    main = None

    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            if node.name == "main":
                main = node
                break

    if main is None:
        raise Exception("No main() function found")

    engine_loop = ast.FunctionDef(
        name="__engine_loop",
        args=main.args,
        body=[
            ast.While(
                test=ast.Constant(value=True),
                body=main.body + [
                    ast.Expr(
                        value=ast.Call(
                            func=ast.Name(id="__engine_update__", ctx=ast.Load()),
                            args=[],
                            keywords=[]
                        )
                    ),
                    ast.Expr(value=ast.Yield(value=None))
                ],
                orelse=[]
            )
        ],
        decorator_list=[]
    )

    for node in ast.walk(main):
        if isinstance(node, ast.Return):
            node.__class__ = ast.Continue

    new_body = []

    for node in tree.body:
        if node != main:
            new_body.append(node)

    new_body.append(engine_loop)

    new_body.append(
        ast.Assign(
            targets=[ast.Name(id="engine", ctx=ast.Store())],
            value=ast.Call(
                func=ast.Name(id="__engine_loop", ctx=ast.Load()),
                args=[],
                keywords=[]
            )
        )
    )

    tree.body = new_body
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)
`);

    pyodide.runPython(`
mouse = {"x": 0, "y": 0, "clicked": False}

def setCamera(zoom=None, x=None, y=None):
    return js_setCamera(zoom, x, y)

def getCamera():
    return json.loads(js_getCamera())

def __engine_update__():
    global mouse
    mouse = getMouseData()

def addPoint(x, y, color="#6400d7", size=0.3, layer=0):
    return js_addPoint(x, y, color, size, layer)

def setPoint(id, x=None, y=None, color=None, size=None, layer=None):
    return js_setPoint(id, x, y, color, size, layer)

def addLine(x1, y1, x2, y2, color="#6400d7", size=2, layer=0):
    return js_addLine(x1, y1, x2, y2, color, size, layer)

def setLine(id, x1=None, y1=None, x2=None, y2=None, color=None, size=None, layer=None):
    return js_setLine(id, x1, y1, x2, y2, color, size, layer)

def addCircle(x, y, radius, color="#6400d7", size=2, layer=0):
    return js_addCircle(x, y, radius, color, size, layer)

def setCircle(id, x=None, y=None, radius=None, color=None, size=None, layer=None):
    return js_setCircle(id, x, y, radius, color, size, layer)

def addText(x, y, text, color="#6400d7", size=14, layer=0):
    return js_addText(x, y, text, color, size, layer)

def setText(id, x=None, y=None, text=None, color=None, size=None, layer=None):
    return js_setText(id, x, y, text, color, size, layer)

def addPolygon(points, color="#6400d7", size=2, layer=0):
    return js_addPolygon(points, color, size, layer)

def setPolygon(id, points=None, color=None, size=None, layer=None):
    return js_setPolygon(id, points, color, size, layer)

def clearGraph():
    return js_clearGraph()

def removePoint(id):
    return js_removePoint(id)

def removeLine(id):
    return js_removeLine(id)

def removeCircle(id):
    return js_removeCircle(id)

def removeText(id):
    return js_removeText(id)

def removePolygon(id):
    return js_removePolygon(id)

def getMouseData():
    return json.loads(js_getMouseData())

def isKeyPressed(key):
    return js_isKeyPressed(key)

def getKeyData():
    return js_getKeyData()

def getKeys():
    return js_getKeys()

def addImage(x, y, width, height, src, angle=0, layer=0):
    return js_addImage(x, y, width, height, str(src), angle, layer)

def setImage(id, x=None, y=None, width=None, height=None, src=None, angle=None, layer=None):
    return js_setImage(id, x, y, width, height, src, angle, layer)

def removeImage(id):
    return js_removeImage(id)
`);

    self.postMessage({ type: "ready" });
}

self.onmessage = async e => {
    if (e.data.type === "run") {
        if (!running) {
            try {
                pyodide.globals.set("user_source", e.data.code);

                pyodide.runPython(`
def __exec_raw(src, glb):
    exec(compile(src, "<transformed>", "exec"), glb)
`);

                const transformed = await pyodide.runPythonAsync("transform(user_source)");

                pyodide.globals.get("__exec_raw")(transformed, pyodide.globals);

                engineGen = pyodide.globals.get("engine");

                running = true;
                lastFrameTime = 0;

                frame();
            } catch (err) {
                self.postMessage({ type: "error", error: err.toString() });
            }
        }
    }

    if (e.data.type === "setFrameRate") {
        const fps = e.data.fps;

        if (typeof fps === "number" && fps > 0) {
            frameRate = fps;
            frameInterval = 1000 / frameRate;
        }

        self.postMessage({ type: "frameRateSet", fps: frameRate });
    }

    if (e.data.type === "mouseMovement") {
        const d = e.data.data;
        mouseData.x = d.x;
        mouseData.y = d.y;
        mouseData.clicked = d.clicked;
    }

    if (e.data.type === "keyEvent") {
        const d = e.data.data;

        if (d.eventType === "keydown") {
            if (!keysPressed.includes(d.key)) {
                keysPressed.push(d.key);
            }
        }

        if (d.eventType === "keyup") {
            keysPressed = keysPressed.filter(key => key !== d.key);
        }
    }

    if (e.data.type === "frame") {
        frame();
    }
};

setInterval(() => {
    if (!pyodide) {
        return;
    }

    const heapMB = pyodide._module.HEAP8.length / 1024 / 1024;

    self.postMessage({ type: "stats", heapMB, fps: Math.round(fps) });
}, 5000);

initPyodide();
