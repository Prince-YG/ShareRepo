from interperter import GameObject,Stage,StageManager,modules,engine_MoveCamera


manager=StageManager()
current=[None]


IMG={
"player":"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Crect x='20' y='10' width='60' height='80' rx='20' fill='%234ade80'/%3E%3Ccircle cx='40' cy='45' r='8' fill='white'/%3E%3Ccircle cx='60' cy='45' r='8' fill='white'/%3E%3C/svg%3E",
"platform":"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Crect width='100' height='100' fill='%23334155'/%3E%3C/svg%3E",
"coin":"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Ccircle cx='50' cy='50' r='40' fill='gold'/%3E%3C/svg%3E",
"enemy":"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Ccircle cx='50' cy='50' r='40' fill='red'/%3E%3C/svg%3E",
"spike":"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Cpath d='M0 100L50 0L100 100' fill='red'/%3E%3C/svg%3E",
"goal":"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Ccircle cx='50' cy='50' r='40' fill='cyan'/%3E%3C/svg%3E"
}


LEVELS=[
{"start":(-10,0),"goal":(40,5),"platforms":[(-10,-5,15),(5,-2,8),(18,2,8),(30,0,10),(40,5,8)],"coins":[(0,0),(18,5),(35,3)],"enemies":[(10,0,3),(25,3,4)],"spikes":[(14,-1,3)]},
{"start":(-10,0),"goal":(45,8),"platforms":[(-10,-5,15),(8,-1,10),(22,4,10),(35,1,10),(45,8,8)],"coins":[(5,2),(22,7),(40,5)],"enemies":[(15,2,3),(32,3,3)],"spikes":[(28,0,3)]},
{"start":(-10,0),"goal":(60,10),"platforms":[(-10,-5,20),(15,0,8),(30,5,8),(45,2,10),(60,10,8)],"coins":[(10,1),(30,8),(55,5)],"enemies":[(20,3,4),(45,5,4)],"spikes":[(38,1,3)]}
]


platform=GameObject("Platform",sprite=IMG["platform"],height=1.5,collidable=True)
coin=GameObject("Coin",sprite=IMG["coin"],width=1,height=1)
enemy=GameObject("Enemy",sprite=IMG["enemy"],width=2,height=2,speed=3,direction=1)
spike=GameObject("Spike",sprite=IMG["spike"],height=2)
goal=GameObject("Goal",sprite=IMG["goal"],width=3,height=3)


@enemy.setLoop()
def move(self,dt):
    self.x+=self.speed*self.direction*dt
    if self.x<self.left_limit or self.x>self.right_limit:self.direction*=-1


player=GameObject("Player",sprite=IMG["player"],width=2,height=2.4,spawn=(0,0),level=0,jumps=0,max_jumps=2,collidable=True)


player.importModule(modules.SideMovement,"movement",speed=10,jump=16,left="a",right="d",jump_key=" ")
player.importModule(modules.Gravity,"gravity",strength=30)
player.importModule(modules.DumbPhysics,"physics")
player.importModule(modules.Collision,"collision")


@player.on_key("f")
def boost(self):
    self.movement.speed=20


@player.on_key("d")
def tuff(self):
    print("dih mode acivated")


def respawn(self):
    self.x,self.y=self.spawn
    self.velocity_x=self.velocity_y=0


@player.on_collision("coin")
def collect(self,coin):
    coin.destroy()


@player.on_collision("enemy")
def enemy_hit(self,enemy):
    print("hit")
    respawn(self)


@player.on_collision("spike")
def spike_hit(self,spike):
    print("spike")
    respawn(self)


@player.on_collision("goal")
def goal_hit(self,goal):
    print("goal")
    load_level((self.level+1)%len(LEVELS))


@player.setLoop()
def loop(self,dt):
    engine_MoveCamera(1000,self.x,self.y)
    if self.y<-30:
        self.x,self.y=self.spawn
        self.velocity_x=self.velocity_y=0


def build(n):
    data=LEVELS[n]
    stage=Stage("Level"+str(n))
    stage.add_to_stage(GameObject("point",kind="point",color="#123",size=1000,layer=-10))


    root=GameObject("Objects")
    stage.add_to_stage(root)


    for x,y,w in data["platforms"]:
        platform.Clone(parent=root,x=x,y=y,width=w,tags=["platform"],collidable=True)


    for x,y in data["coins"]:
        coin.Clone(parent=root,x=x,y=y,tags=["coin"])


    for x,y,r in data["enemies"]:
        enemy.Clone(parent=root,x=x,y=y,left_limit=x-r,right_limit=x+r,tags=["enemy"])


    for x,y,w in data["spikes"]:
        spike.Clone(parent=root,x=x,y=y,width=w,tags=["spike"])


    goal.Clone(parent=root,x=data["goal"][0],y=data["goal"][1],tags=["goal"])
    return stage


def load_level(n):
    if current[0]:
        current[0].remove_from_stage(player)
        manager.unload(current[0])


    s=build(n)


    player.x,player.y=LEVELS[n]["start"]
    player.spawn=LEVELS[n]["start"]
    player.level=n
    player.velocity_x=player.velocity_y=0


    s.add_to_stage(player)
    manager.load(s)
    current[0]=s


load_level(0)


def main():
    manager.update()

