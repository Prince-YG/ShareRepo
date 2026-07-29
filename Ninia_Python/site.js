// "front end" even tho there's no server but you get what it means
window.addEventListener("load", () => {

    const ce = new ComputeEngine();

    let pendingCode = null;


    function tryRunPending() {

        const GE = window.GraphEngine;

        if (
            GE &&
            GE.pythonReady &&
            pendingCode !== null
        ) {

            console.log("RANN");

            GE.runPython(pendingCode);

            pendingCode = null;

        }

    }


    function waitForPython(callback) {

        const check = setInterval(() => {

            if (
                window.GraphEngine &&
                window.GraphEngine.pythonReady
            ) {

                callback();

                clearInterval(check);

            }

        }, 100);

    }


    let socketRef = null;


    waitForPython(() => {

        console.log("Graph engine ready");


        tryRunPending();


        // =========================
        // LOG DATA
        // =========================

        window.GraphEngine.onLog = (data) => {

            if (
                socketRef &&
                socketRef.readyState === WebSocket.OPEN
            ) {

                socketRef.send(
                    JSON.stringify({
                        type: "log",
                        data: String(data)
                    })
                );

            }

        };


        // =========================
        // STATS DATA
        // =========================

        window.GraphEngine.onStats = (data) => {

            if (
                socketRef &&
                socketRef.readyState === WebSocket.OPEN
            ) {

                socketRef.send(
                    JSON.stringify({
                        type: "stats",
                        data
                    })
                );

            }

        };


        // =========================
        // PYTHON ERROR DATA
        // =========================

        window.GraphEngine.onError = (data) => {
   
            console.log(
                "Forwarding Python error:",
                data
            );


            if (
                socketRef &&
                socketRef.readyState === WebSocket.OPEN
            ) {

                socketRef.send(
                    JSON.stringify({
                        type: "error",
                        data
                    })
                );

            }

        };

    });


    // =========================
    // CONNECT TO PYTHON ENGINE
    // =========================

    function connect() {

        const socket = new WebSocket(
            "ws://localhost:8765"
        );


        socketRef = socket;


        socket.onopen = () => {

            console.log(
                "Connected to Engine"
            );


            socket.send(
                JSON.stringify({
                    type: "ready"
                })
            );

        };


        socket.onmessage = (e) => {

            const msg = JSON.parse(
                e.data
            );


            console.log(
                "Received:",
                msg
            );


            if (
                msg.type === "python"
            ) {

                console.log(
                    "RECEIVED PYTHON CODE"
                );


                console.log(
                    msg.code
                );


                pendingCode = msg.code;


                tryRunPending();

            }

        };


        socket.onerror = () => {

            console.log(
                "Engine socket error, will retry"
            );

        };


        socket.onclose = () => {

            console.log(
                "Engine socket closed, retrying in 500ms"
            );


            setTimeout(
                connect,
                500
            );

        };

    }


    connect();

});