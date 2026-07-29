import http.server
import socketserver
import threading
import webview
import websockets
import asyncio
import json
import os
import functools


# =========================
# PATHS
# =========================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

HTML = "html.html"


# HTTP server serves the folder where Engine.py is located
Handler = functools.partial(
    http.server.SimpleHTTPRequestHandler,
    directory=BASE_DIR
)


def make_window_api(engine):

    class _WindowAPI:
        def resize(self, width, height):
            engine.window.resize(int(width), int(height))
            return True

        def toggle_fullscreen(self):
            engine.window.toggle_fullscreen()
            return True

        def set_fullscreen(self, on: bool):
            if on != engine.is_fullscreen:
                engine.window.toggle_fullscreen()
                engine.is_fullscreen = on
            return engine.is_fullscreen

        def maximize(self):
            engine.window.maximize()
            return True

        def minimize(self):
            engine.window.minimize()
            return True

        def restore(self):
            engine.window.restore()
            return True

        def get_size(self):
            return {
                "width": engine.window.width,
                "height": engine.window.height
            }

    return _WindowAPI()
class Engine:

    def __init__(
        self,
        kiosk=True,
        width=1280,
        height=800,
        resizable=True,
        debug=False
    ):

        self.server = None
        self.websocket = None

        self.loop = None

        self.running = False

        self.port = 8000
        self.ws_uri = "ws://localhost:8765"

        self.kiosk = kiosk
        self.width = width
        self.height = height
        self.resizable = resizable
        self.is_fullscreen = kiosk

        self.window = None
        self.api = make_window_api(self)

        self.browser_connected = threading.Event()
        self.ws_ready = threading.Event()

        self.debug = debug

        # Python code waiting to be sent to the browser
        self.code = None


    def handle_browser_message(self, raw):
        print(raw)
        try:
            msg = json.loads(raw)


        except (TypeError, ValueError):
            return

        if msg.get("type") == "log":

            print(msg.get("data"))

        elif msg.get("type") == "error":

            print("PYTHON ERROR:", msg.get("data"))

        elif msg.get("type") == "stats":

            print("STATS:", msg.get("data"))
    def sendCode(self, message):

        async def sendCodeToSite():

            if self.websocket is None:

                raise RuntimeError(
                    "WebSocket is not connected"
                )

            await self.websocket.send(
                json.dumps(message)
            )


        future = asyncio.run_coroutine_threadsafe(
            sendCodeToSite(),
            self.loop
        )

        future.result()


    def run(self, file):

        print("Starting engine...")

        self.start_server()

        self.connect_browser()

        self.ws_ready.wait()

        # Load the Python file before creating the browser window
        self.load_game(file)

        self.create_window()


        def wait_and_start():

            self.browser_connected.wait()

            self.main_loop()


        threading.Thread(
            target=wait_and_start,
            daemon=True
        ).start()


        webview.start(

            gui="edgechromium",

            debug=self.debug,

            private_mode=False

        )


    def start_server(self):

        print("Starting localhost...")

        self.server = socketserver.TCPServer(

            ("", self.port),

            Handler

        )


        self.server_thread = threading.Thread(

            target=self.server.serve_forever,

            daemon=True

        )

        self.server_thread.start()


        print(
            f"Serving HTTP on port {self.port}..."
        )


    def create_window(self):

        self.window = webview.create_window(

            "Ninia",

            url=f"http://localhost:{self.port}/{HTML}",

            width=self.width,

            height=self.height,

            fullscreen=self.kiosk,

            resizable=self.resizable,

            js_api=self.api,

        )


        self.window.events.closing += self._on_closing


    def _on_closing(self):

        self.running = False


    def load_game(self, file):

        path = os.path.join(BASE_DIR, file)

        print("Loading:", path)


        with open(path, "r", encoding="utf-8") as f:

            self.code = f.read()


        print("Code loaded.")

        # Do NOT send the code here.
        #
        # The WebSocket handler sends it after
        # the frontend says it is ready.


    def main_loop(self):

        import time

        print("Engine running.")

        self.running = True


        while self.running:

            time.sleep(1 / 60)


    async def start_ws(self):

        async def handler(websocket):

            print("Browser connected!")

            self.websocket = websocket

            self.browser_connected.set()


            try:

                async for raw in websocket:

                    try:

                        data = json.loads(raw)

                    except json.JSONDecodeError:

                        continue


                    if data.get("type") == "ready":

                        print("Browser frontend is ready!")


                        if self.code is None:

                            print(
                                "ERROR: No Python code has been loaded."
                            )

                            continue


                        await websocket.send(

                            json.dumps({

                                "type": "python",

                                "code": self.code

                            })

                        )


                        print("Code sent!")


                    else:

                        self.handle_browser_message(raw)


            finally:

                self.websocket = None


        async with websockets.serve(

            handler,

            "localhost",

            8765

        ):

            print(
                "WebSocket server running on port 8765"
            )

            self.ws_ready.set()

            await asyncio.Future()


    def connect_browser(self):

        print("Waiting for browser...")


        def run_ws_server():

            loop = asyncio.new_event_loop()

            asyncio.set_event_loop(loop)

            self.loop = loop


            loop.run_until_complete(

                self.start_ws()

            )


        threading.Thread(

            target=run_ws_server,

            daemon=True

        ).start()


    def stop(self):

        self.running = False


        if self.window:

            self.window.destroy()