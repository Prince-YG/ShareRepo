import math,random
import __main__
import time
import copy


def engine_Keys():
    return __main__.getKeys()
def engine_MouseData():
    return __main__.getMouseData()
def engine_addPoint(*a, **k):
    return __main__.addPoint(*a, **k)
def engine_setPoint(*a, **k):
    return __main__.setPoint(*a, **k)
def engine_removePoint(*a, **k):
    return __main__.removePoint(*a, **k)
def engine_addImage(*a, **k):
  
    return __main__.addImage(*a, **k)
def engine_setImage(*a, **k):
    return __main__.setImage(*a, **k)
def engine_removeImage(*a, **k):
    return __main__.removeImage(*a, **k)
def engine_MoveCamera(zoom, x, y):
    return __main__.setCamera(zoom, x, y)






radio = []


                                                       
class Module:


    def register(self, name_or_func=None):


        if callable(name_or_func):


            setattr(
                self,
                name_or_func.__name__,
                name_or_func
            )


            return name_or_func


        def decorator(func):


            setattr(
                self,
                name_or_func or func.__name__,
                func
            )


            return func


        return decorator




class modules:


               




             
    class Velocity(Module):
        def __init__(self):
            self.active = True


        def update(self,obj,dt):
            pass
    class Gravity(Module):
        def __init__(self, strength=980):
            self.strength = strength
            self.active = True
        def update(self, obj, dt):
                    obj.velocity_y -= self.strength * dt

    class DumbPhysics(Module):

        def __init__(self):
            self.active = True
            self.previous_keys = set()


        def update(self,obj,dt):

            if not hasattr(obj,"velocity_x"):
                obj.velocity_x = 0

            if not hasattr(obj,"velocity_y"):
                obj.velocity_y = 0


            colliders = [
                other
                for other in obj._stage.search(obj._stage.objects)
                if other is not obj and getattr(other,"collidable",False)
            ]


                                                  
            was_grounded = getattr(obj,"grounded",False)

                                                              
            obj.grounded = False



                                   
                           
                                   

            if hasattr(obj,"side_movement"):

                data = obj.side_movement

                keys = set(engine_Keys())

                obj.velocity_x = 0


                if data["left"] in keys:
                    obj.velocity_x = -data["speed"]

                if data["right"] in keys:
                    obj.velocity_x = data["speed"]


                jump_pressed = (
                    data["jump_key"] in keys
                    and data["jump_key"] not in self.previous_keys
                )


                if jump_pressed and was_grounded:
                    obj.velocity_y = data["jump"]


                self.previous_keys = keys



                                   
                         
                                   

            obj.x += obj.velocity_x * dt


            for p in colliders:

                if self.hit(obj,p):

                    if obj.velocity_x > 0:
                        obj.x = p.x - p.width/2 - obj.width/2

                    elif obj.velocity_x < 0:
                        obj.x = p.x + p.width/2 + obj.width/2

                    obj.velocity_x = 0



                                   
                         
                                   

            old_y = obj.y

            obj.y += obj.velocity_y * dt


            for p in colliders:

                if self.hit(obj,p):

                                     
                    if obj.velocity_y <= 0 and old_y >= p.y:

                        obj.y = p.y + p.height/2 + obj.height/2
                        obj.velocity_y = 0
                        obj.grounded = True


                                 
                    elif obj.velocity_y > 0:

                        obj.y = p.y - p.height/2 - obj.height/2
                        obj.velocity_y = 0


        def hit(self,a,b):

            return (
                abs(a.x-b.x)*2 < (a.width+b.width)
                and
                abs(a.y-b.y)*2 < (a.height+b.height)
            )

    class Collision(Module):


        def __init__(self):
            self.active = True




        def update(self,obj,dt):


            obj.collisions = []


            for other in obj._stage.search(obj._stage.objects):


                if other is obj:
                    continue


                if self.check(obj,other):
                    for tag,func in obj.collisionevents:
                        if tag in other.tags:
                            func(obj,other)










        def check(self,a,b):


            return (
                abs(a.x-b.x) < (a.width+b.width)/2 and
                abs(a.y-b.y) < (a.height+b.height)/2
            )

    class TopDownMovement(Module):

        def __init__(
            self,
            speed=200,
            up="w",
            down="s",
            left="a",
            right="d"
        ):
            self.speed=speed
            self.up=up
            self.down=down
            self.left=left
            self.right=right
            self.active=True


        def update(self,obj,dt):

            keys=set(engine_Keys())

            obj.velocity_x=0
            obj.velocity_y=0


            if self.up in keys:
                obj.velocity_y=self.speed

            if self.down in keys:
                obj.velocity_y=-self.speed

            if self.left in keys:
                obj.velocity_x=-self.speed

            if self.right in keys:
                obj.velocity_x=self.speed

    class SideMovement(Module):

        requires=["Velocity"]

        def __init__(
            self,
            speed=200,
            jump=400,
            left="a",
            right="d",
            jump_key=""
        ):
            self.speed=speed
            self.jump=jump
            self.left=left
            self.right=right
            self.jump_key=jump_key
            self.active=True


        def update(self,obj,dt):

            obj.side_movement={
                "speed":self.speed,
                "jump":self.jump,
                "left":self.left,
                "right":self.right,
                "jump_key":self.jump_key
            }

class GameObject:


    def __init__(self, name="", parent=None, x=0, y=0, layer=0,
                 kind="image", sprite=None, width=0, height=0, rotation=0,
                 color="#ffffff", size=0.2, visible=True, index=0,active=True,**custom_vars):


        


        self.name = name
        self.x = x
        self.y = y
        self.layer = layer






        self.parent = parent
        self.children = []
        self.index = index
                 
        self.kind = kind
        self.sprite = sprite
        self.width = width
        self.height = height
        self.rotation = rotation
        self.color = color
        self.size = size
        self.visible = visible
        self._draw_id = None
        self.active = active


               
        self.loop = None
        self.conditions = []
        self.timers = []
        self.listeners = []
        self.clones = {}
        self.tags = []




               
        self._key_handlers = {}
        self._key_held_handlers = {}
        self._click_handler = None
        self._hover_enter_handler = None
        self._hover_exit_handler = None
        self._was_hovered = False
        self._was_clicked = False
        self._prev_keys = set()






                      
        self.modules = []
        self.velocity_x = 0
        self.velocity_y = 0
        self.touching = False
        self.collisions = []
        self.collisionevents = []
        self.grounded = False

                          
        for k, v in custom_vars.items():
            setattr(self, k, v)


        if parent:
            parent.add_object(self)

        




    def register(self, name=None):


        def decorator(func):


            def wrapper(*args, **kwargs):
                return func(self, *args, **kwargs)


            setattr(self, name or func.__name__, wrapper)


            return func


        return decorator


   
    def importModule(self, module, name=None, *args, **kwargs):


   
        if isinstance(module, type):


            module = module(*args,**kwargs)
        module_name = (name or module.__class__.__name__)
        requirements = getattr(module,"requires",[])
        for required_name in requirements:


            if not self.hasModule(required_name):


                required_module = getattr(
                    modules,
                    required_name
                )


                self.importModule(required_module,required_name)
        self.modules.append(module)
        setattr(self,module_name,module)
        return self




    def hasModule(self, module_name):


        for module in self.modules:


            if module.__class__.__name__ == module_name:


                return True


        return False


   
    def Clone(self, parent=None, name=None, **kwargs):
        clone = copy.deepcopy(self)


        clone.parent = None
        clone.children = []
        clone._draw_id = None


        if name:
            clone.name = f"{name}__{len(self.clones)}"
            self.clones[clone.name] = clone


        for key, value in kwargs.items():
            setattr(clone, key, value)


        if parent:
            parent.add_object(clone)


        elif hasattr(self, "_stage"):
            self._stage.add_to_stage(clone)


        return clone
    def setLoop(self):


        def decorator(func):
            self.loop = func
            return func


        return decorator




    def when(self, condition):


        def decorator(func):


            self.conditions.append({
                "condition": condition,
                "function": func,
                "was_true": False
            })


            return func


        return decorator


    def on_collision(self, tag):


        def decorator(func):


            self.collisionevents.append([tag,func])


        return decorator


    def listen(self, title):
        def decorator(func):
            self.listeners.append({
                "title": title,
                "function": func
            })
            return func


        return decorator




    def every(self, seconds):


        def decorator(func):


            self.timers.append({
                "function": func,
                "seconds": seconds,
                "time": 0
            })


            return func


        return decorator




    def run_logic(self, dt):




        if not self.active:
            return


        for module in self.modules:


            if module.active:


                module.update(
                    self,
                    dt
                )




        if self.loop:
            self.loop(self, dt)


        for condition in self.conditions:


            result = condition["condition"](self)


            if result and not condition["was_true"]:
                condition["function"](self)


            condition["was_true"] = result


        for timer in self.timers:


            timer["time"] += dt


            if timer["time"] >= timer["seconds"]:


                timer["function"](self)


                timer["time"] = 0


        for child in self.children:
            child.run_logic(dt)


        for listener in self.listeners:
            for event in radio:
                if event["title"] == listener["title"]:
                    listener["function"](
                        self,
                        *event["args"],
                        **event["kwargs"]
                    )


    def on_key(self, key):


        def decorator(func):
            self._key_handlers[key] = func
            return func


        return decorator




    def on_key_held(self, key):


        def decorator(func):
            self._key_held_handlers[key] = func
            return func


        return decorator




    def _handle_keys(self):


        pressed = set(engine_Keys())




        for key, func in self._key_held_handlers.items():


            if key in pressed:
                func(self)




        for key, func in self._key_handlers.items():


            if key in pressed and key not in self._prev_keys:
                func(self)




        self._prev_keys = pressed




    def is_hovered(self, hit_padding=0):


        mouse = engine_MouseData()


        if self.width == 0 or self.height == 0:
            return False


        half_w = self.width / 2 + hit_padding
        half_h = self.height / 2 + hit_padding


        return (
            self.x - half_w <= mouse["x"] <= self.x + half_w
            and
            self.y - half_h <= mouse["y"] <= self.y + half_h
        )




    def on_click(self):


        def decorator(func):
            self._click_handler = func
            return func


        return decorator




    def on_hover_enter(self):


        def decorator(func):
            self._hover_enter_handler = func
            return func


        return decorator




    def on_hover_exit(self):


        def decorator(func):
            self._hover_exit_handler = func
            return func


        return decorator




    def _handle_mouse(self):


        mouse = engine_MouseData()
        hovered = self.is_hovered()




        if hovered and not self._was_hovered:


            if self._hover_enter_handler:
                self._hover_enter_handler(self)




        if not hovered and self._was_hovered:


            if self._hover_exit_handler:
                self._hover_exit_handler(self)




        self._was_hovered = hovered




        clicked_now = mouse["clicked"] and not self._was_clicked


        if hovered and clicked_now:


            if self._click_handler:
                self._click_handler(self)




        self._was_clicked = mouse["clicked"]




    def handle_input(self):


        self._handle_keys()
        self._handle_mouse()


        for child in self.children:
            child.handle_input()




    def draw(self):


        if self.visible:


            if self.kind == "point":


                if self._draw_id is None:


                    self._draw_id = engine_addPoint(
                        self.x,
                        self.y,
                        self.color,
                        self.size,
                        layer=self.layer
                    )


                else:


                    engine_setPoint(
                        self._draw_id,
                        x=self.x,
                        y=self.y,
                        color=self.color,
                        size=self.size,
                        layer=self.layer
                    )




            elif self.sprite:


                if self._draw_id is None:


                    self._draw_id = engine_addImage(
                        self.x,
                        self.y,
                        self.width,
                        self.height,
                        self.sprite,
                        angle=self.rotation,
                        layer=self.layer
                    )


                else:


                    engine_setImage(
                        self._draw_id,
                        x=self.x,
                        y=self.y,
                        width=self.width,
                        height=self.height,
                        src=self.sprite,
                        angle=self.rotation,
                        layer=self.layer
                    )




        elif self._draw_id is not None:


            if self.kind == "point":
                engine_removePoint(self._draw_id)


            else:
                engine_removeImage(self._draw_id)


            self._draw_id = None




        for child in self.children:
            child.draw()




    def destroy(self):


        if self._draw_id is not None:


            if self.kind == "point":
                engine_removePoint(self._draw_id)


            else:
                engine_removeImage(self._draw_id)


            self._draw_id = None




        if self.parent:
            self.parent.remove_object(self)


        for x in list(self.children):
            x.destroy()
        if hasattr(self, "_stage") and self in self._stage.objects:
            self._stage.objects.remove(self)


    def add_object(self,obj):

        if obj not in self.children:

            if obj.parent:
                obj.parent.remove_object(obj)

            self.children.append(obj)
            obj.parent=self

            if hasattr(self,"_stage"):
                obj._stage=self._stage
            elif isinstance(self,Stage):
                obj._stage=self



    def remove_object(self, obj):


        if obj in self.children:


            self.children.remove(obj)
            obj.parent = None




    def get_child(self, name):


        for child in self.children:


            if child.name == name:
                return child


        return None




    def get_parent(self):
        return self.parent




    def get_master(self):


        parent = self.get_parent()


        if not parent:
            return None


        while parent.get_parent():
            parent = parent.get_parent()


        return parent




    def set(self, variable, value):
        setattr(self, variable, value)




    def get(self, variable, default=None):
        return getattr(self, variable, default)




    def find(self, name):


        if self.name == name:
            return self




        for child in self.children:


            result = child.find(name)


            if result:
                return result


        return None




    def print_tree(self, indent=0):


        print(" " * indent + self.name)


        for child in self.children:
            child.print_tree(indent + 4)




stageLoops = []
import time


_last_time = time.perf_counter()










def emit(title, *args, **kwargs):
    radio.append({
        "title": title,
        "args": args,
        "kwargs": kwargs
    })
def readRadio():
    return radio
def is_listening(title):
    return any(
        event["title"] == title
        for event in radio)
def dt():
    global _last_time
    now = time.perf_counter()
    delta = now - _last_time
    _last_time = now
    return min(delta, 0.05)
class Stage(GameObject):


    def __init__(self, name="", **kwargs):
        super().__init__(name=name, **kwargs)


        self.objects = []
    def PullObjectsViaTags(self, tag,family=True):
       
        taged = []


        for obj in self.search(self.objects,family):
            for tags in obj.tags:
                if tags == tag:
                    taged.append(obj)
        return taged
       


    def search(self, objects,family = True):
        found = []
        for obj in objects:
            found.append(obj)
            if family:
                found.extend(self.search(obj.children))
        return found



    def add_to_stage(self,obj):

        if obj not in self.objects:
            self.objects.append(obj)

        def give_stage(o,stage):
            o._stage=stage
            for c in o.children:
                give_stage(c,stage)

        give_stage(obj,self)

        self.add_object(obj)


    def remove_from_stage(self, obj):


        if obj in self.objects:


            self.objects.remove(obj)


        self.remove_object(obj)


        if hasattr(obj, "_stage"):


            obj._stage = None


    def clear(self):


        for obj in list(self.objects):
            obj.destroy()
        self.objects.clear()


    def draw_stage(self):
        for obj in self.objects:
            obj.draw()


    def handle_stage_input(self):
        for obj in self.objects:
                obj.handle_input()
    def run_stage_loops(self, dt):
        for obj in self.objects:
            obj.run_logic(dt)




def run_loops():
    for obj in list(stageLoops):
        if hasattr(obj, "loop"):
            obj.loop()
class StageManager:


    def __init__(self):


        self.loaded_stages = []


                                      
        self._to_load = []
        self._to_unload = []




    def load(self, stage):


        if stage not in self.loaded_stages and stage not in self._to_load:


            self._to_load.append(stage)




    def unload(self, stage):


        if stage not in self._to_unload:


            self._to_unload.append(stage)




    def _apply_changes(self):


        for stage in self._to_unload:


            if stage in self.loaded_stages:


                self.loaded_stages.remove(stage)


                stage.clear()




        self._to_unload.clear()




        for stage in self._to_load:


            if stage not in self.loaded_stages:


                self.loaded_stages.append(stage)




        self._to_load.clear()




    def update(self):


        delta = dt()




                               
        self._apply_changes()




                                                         
        for stage in list(self.loaded_stages):


            stage.handle_stage_input()


            stage.run_stage_loops(delta)


            stage.draw_stage()
        radio.clear()