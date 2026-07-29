import sys



from Ninia_Python.Engine import Engine


engine = Engine(
    kiosk=False,
    width=400,
    height=300,
    resizable=True,
    debug=True
)


engine.run(
    r"C:\Users\Test\Code\Projects\Ninia_GAME\tester.py"
)




