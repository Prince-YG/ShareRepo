import math
import random


# =========================
# ASSETS
# =========================

SHIP_IMG = "https://raw.githubusercontent.com/willashley23/Asteroids/master/images/galaga_ship.png"
ASTEROID_IMG = "https://raw.githubusercontent.com/willashley23/Asteroids/master/images/asteroid1.png"
LASER_IMG = "https://raw.githubusercontent.com/willashley23/Asteroids/master/images/laser.png"
ENEMY_IMG = "https://raw.githubusercontent.com/willashley23/Asteroids/master/images/galaga_ship.png"


WORLD = 90
DT = 1 / 60

ROT_SPEED = 3
THRUST = 20
DRAG = 0.995
SHIP_SIZE = 2

BULLET_SPEED = 60
BULLET_LIFE = 50
FIRE_DELAY = 5

SPLIT_MIN_R = 3.5
SPLIT_SIZE_FACTOR = 0.55

STAR_COUNT = 140
STAR_FIELD = WORLD * 2.2

LIVES_START = 3
INVINCIBLE_TIME = 120       # frames of post-respawn invincibility
FLICKER_INTERVAL = 6        # frames between ship visibility toggles
SHAKE_DECAY = 0.85

BASE_WAVE_ASTEROIDS = 10
WAVE_ASTEROID_STEP = 4
WAVE_MSG_TIME = 90

ENEMY_SIZE = 2.2
ENEMY_SPEED = 14
ENEMY_TURN_SPEED = 1.4
ENEMY_FIRE_RANGE = 90
ENEMY_FIRE_ANGLE = 0.35
ENEMY_FIRE_INTERVAL = 80
ENEMY_BULLET_SPEED = 45
ENEMY_BULLET_LIFE = 60
ENEMY_SPAWN_BASE = 150
ENEMY_SCORE = 50


ship = {}
bullets = []
asteroids = []
particles = []
stars = []
enemies = []
enemy_bullets = []

score = 0
best_score = 0
lives = LIVES_START
wave = 0
game_over = False
started = False

fire_timer = 0
invincible_timer = 0
flicker_counter = 0
ship_visible = True

shake_timer = 0
shake_mag = 0

popup_timer = 0
wave_msg_timer = 0

enemy_spawn_timer = ENEMY_SPAWN_BASE

camera_x = 0
camera_y = 0
camera_lag = 0.06


# =========================
# HELPERS
# =========================

def wrap(v):
    if v > WORLD:
        return v - 2 * WORLD
    if v < -WORLD:
        return v + 2 * WORLD
    return v


def angle_diff(a, b):
    d = (a - b) % (2 * math.pi)
    if d > math.pi:
        d -= 2 * math.pi
    return d


def trigger_shake(mag, time):
    global shake_timer, shake_mag
    shake_timer = time
    shake_mag = max(shake_mag, mag)


def spawn_particle(x, y, color, size, life, speed=8):
    p = {
        "x": x,
        "y": y,
        "vx": random.uniform(-speed, speed),
        "vy": random.uniform(-speed, speed),
        "life": life,
        "max": life,
    }
    p["id"] = addPoint(x, y, color, size, layer=1)
    particles.append(p)


def asteroid_explosion(a):
    for i in range(25):
        spawn_particle(
            a["x"], a["y"],
            random.choice(["#ffaa33", "#ff6633", "#ffffff"]),
            random.uniform(0.1, 0.35),
            random.randint(15, 40),
        )


def ship_explosion(x, y):
    for i in range(40):
        spawn_particle(
            x, y,
            random.choice(["#ffffff", "#ff3344", "#ffaa33"]),
            random.uniform(0.15, 0.4),
            random.randint(20, 55),
            speed=14,
        )


def enemy_explosion(x, y):
    for i in range(30):
        spawn_particle(
            x, y,
            random.choice(["#ff4477", "#ffcc33", "#ffffff"]),
            random.uniform(0.12, 0.32),
            random.randint(18, 45),
            speed=12,
        )


# =========================
# STATIC OBJECTS
# =========================

ship["x"] = 0
ship["y"] = 0
ship["vx"] = 0
ship["vy"] = 0
ship["angle"] = math.pi / 2
ship["id"] = addImage(0, 0, SHIP_SIZE * 2, SHIP_SIZE * 2, SHIP_IMG,
                       angle=ship["angle"], layer=5)

shield_id = addPoint(0, 0, "#66ccff", 0, layer=6)

stats = addText(0, 4, "", "#ffffff", 4, layer=10)
game_text = addText(0, 20, "", "#ff4444", 7, layer=20)
popup_text = addText(0, 0, "", "#ffdd44", 3, layer=8)
wave_text = addText(0, 12, "", "#66ccff", 5, layer=15)


def spawn_starfield():
    for i in range(STAR_COUNT):
        x = random.uniform(-STAR_FIELD, STAR_FIELD)
        y = random.uniform(-STAR_FIELD, STAR_FIELD)
        size = random.uniform(0.08, 0.22)
        color = random.choice(["#ffffff", "#aabbff", "#888899"])
        sid = addPoint(x, y, color, size, layer=0)
        stars.append({"id": sid, "x": x, "y": y, "base": size, "phase": random.uniform(0, 6.28)})


spawn_starfield()


# =========================
# SPAWNING
# =========================

def spawn_asteroid(x=None, y=None, r=None):
    if x is None:
        while True:
            x = random.uniform(-WORLD, WORLD)
            y = random.uniform(-WORLD, WORLD)
            if math.hypot(x - ship["x"], y - ship["y"]) > 15:
                break

    if r is None:
        r = random.uniform(3, 8)

    speed = random.uniform(2, 8)
    angle = random.random() * math.pi * 2

    a = {
        "x": x, "y": y,
        "vx": math.cos(angle) * speed,
        "vy": math.sin(angle) * speed,
        "r": r,
        "angle": random.random() * math.pi * 2,
        "spin": random.uniform(-1.5, 1.5),
    }
    a["id"] = addImage(x, y, r * 2, r * 2, ASTEROID_IMG, angle=a["angle"], layer=2)
    asteroids.append(a)


def split_asteroid(a):
    if a["r"] > SPLIT_MIN_R:
        for i in range(2):
            spawn_asteroid(x=a["x"], y=a["y"], r=a["r"] * SPLIT_SIZE_FACTOR)


def start_wave():
    global wave, wave_msg_timer
    wave += 1
    count = BASE_WAVE_ASTEROIDS + wave * WAVE_ASTEROID_STEP
    for i in range(count):
        spawn_asteroid()
    setText(wave_text, x=ship["x"], y=ship["y"] + 12, text=f"WAVE {wave}")
    wave_msg_timer = WAVE_MSG_TIME


def max_enemies():
    return min(2 + wave // 2, 6)


def spawn_enemy():
    while True:
        x = random.uniform(-WORLD, WORLD)
        y = random.uniform(-WORLD, WORLD)
        if math.hypot(x - ship["x"], y - ship["y"]) > 25:
            break

    e = {
        "x": x, "y": y,
        "angle": random.random() * math.pi * 2,
        "fire_timer": random.randint(20, ENEMY_FIRE_INTERVAL),
    }
    e["id"] = addImage(x, y, ENEMY_SIZE * 2, ENEMY_SIZE * 2, ENEMY_IMG,
                        angle=e["angle"], layer=5)
    enemies.append(e)


def shoot_enemy_bullet(e):
    a = e["angle"]
    x = e["x"] + math.cos(a) * ENEMY_SIZE
    y = e["y"] + math.sin(a) * ENEMY_SIZE
    b = {
        "x": x, "y": y,
        "vx": math.cos(a) * ENEMY_BULLET_SPEED,
        "vy": math.sin(a) * ENEMY_BULLET_SPEED,
        "life": ENEMY_BULLET_LIFE,
    }
    b["id"] = addImage(x, y, 1.5, 0.6, LASER_IMG, angle=a, layer=4)
    enemy_bullets.append(b)


# =========================
# RESET / CLEAR
# =========================

def clear_objects():
    for b in bullets:
        removeImage(b["id"])
    for a in asteroids:
        removeImage(a["id"])
    for p in particles:
        removePoint(p["id"])
    for e in enemies:
        removeImage(e["id"])
    for b in enemy_bullets:
        removeImage(b["id"])
    bullets.clear()
    asteroids.clear()
    particles.clear()
    enemies.clear()
    enemy_bullets.clear()


def show_ship():
    global ship_visible
    if ship["id"] is None:
        ship["id"] = addImage(ship["x"], ship["y"], SHIP_SIZE * 2, SHIP_SIZE * 2,
                               SHIP_IMG, angle=ship["angle"], layer=5)
    ship_visible = True


def hide_ship():
    global ship_visible
    if ship["id"] is not None:
        removeImage(ship["id"])
        ship["id"] = None
    ship_visible = False


def respawn():
    global invincible_timer, flicker_counter
    ship["x"] = 0
    ship["y"] = 0
    ship["vx"] = 0
    ship["vy"] = 0
    ship["angle"] = math.pi / 2
    show_ship()
    setImage(ship["id"], x=0, y=0, angle=ship["angle"])
    invincible_timer = INVINCIBLE_TIME
    flicker_counter = 0


def apply_ship_damage():
    """Handles the ship taking a hit: explosion, shake, life loss, respawn/game over."""
    global lives, game_over
    ship_explosion(ship["x"], ship["y"])
    trigger_shake(10, 20)
    lives -= 1

    if lives <= 0:
        game_over = True
        hide_ship()
        setPoint(shield_id, x=ship["x"], y=ship["y"], size=0)
        setText(game_text, text="GAME OVER - PRESS R")
    else:
        respawn()


def reset():
    global score, lives, wave, game_over, started, invincible_timer, enemy_spawn_timer

    clear_objects()
    show_ship()

    ship["x"] = 0
    ship["y"] = 0
    ship["vx"] = 0
    ship["vy"] = 0
    ship["angle"] = math.pi / 2
    setImage(ship["id"], x=0, y=0, angle=ship["angle"])

    score = 0
    lives = LIVES_START
    wave = 0
    game_over = False
    started = True
    invincible_timer = INVINCIBLE_TIME
    enemy_spawn_timer = ENEMY_SPAWN_BASE

    setText(game_text, text="")
    setText(wave_text, text="")
    start_wave()


def shoot():
    a = ship["angle"]
    x = ship["x"] + math.cos(a) * SHIP_SIZE
    y = ship["y"] + math.sin(a) * SHIP_SIZE

    b = {
        "x": x, "y": y,
        "vx": math.cos(a) * BULLET_SPEED,
        "vy": math.sin(a) * BULLET_SPEED,
        "life": BULLET_LIFE,
        "angle": a,
    }
    b["id"] = addImage(x, y, 1.5, 0.6, LASER_IMG, angle=a, layer=4)
    bullets.append(b)


start_wave()
setText(game_text, text="WASD to move, SPACE to shoot")


# =========================
# MAIN LOOP
# =========================

def main():
    global fire_timer, score, best_score, lives, game_over, started
    global camera_x, camera_y
    global invincible_timer, flicker_counter, ship_visible
    global shake_timer, shake_mag, popup_timer, wave_msg_timer
    global enemy_spawn_timer

    keys = getKeys()

    if not started:
        if keys:
            started = True
            setText(game_text, text="")

    if game_over:
        if "r" in keys:
            reset()

    elif started:

        if "a" in keys:
            ship["angle"] += ROT_SPEED * DT
        if "d" in keys:
            ship["angle"] -= ROT_SPEED * DT

        if "w" in keys:
            ship["vx"] += math.cos(ship["angle"]) * THRUST * DT
            ship["vy"] += math.sin(ship["angle"]) * THRUST * DT

            trail_x = ship["x"] - math.cos(ship["angle"]) * SHIP_SIZE
            trail_y = ship["y"] - math.sin(ship["angle"]) * SHIP_SIZE
            spawn_particle(trail_x, trail_y, "#33ccff", random.uniform(0.1, 0.3), 20)

        if fire_timer > 0:
            fire_timer -= 1
        if " " in keys and fire_timer <= 0:
            shoot()
            fire_timer = FIRE_DELAY

        # physics
        ship["vx"] *= DRAG
        ship["vy"] *= DRAG
        ship["x"] = wrap(ship["x"] + ship["vx"] * DT)
        ship["y"] = wrap(ship["y"] + ship["vy"] * DT)

        # invincibility flicker
        if invincible_timer > 0:
            invincible_timer -= 1
            flicker_counter += 1
            if flicker_counter >= FLICKER_INTERVAL:
                flicker_counter = 0
                if ship_visible:
                    hide_ship()
                else:
                    show_ship()
            shield_r = SHIP_SIZE * 1.6
            setPoint(shield_id, x=ship["x"], y=ship["y"], size=shield_r * 0.35)
        else:
            if not ship_visible:
                show_ship()
            setPoint(shield_id, x=ship["x"], y=ship["y"], size=0)

        if ship["id"] is not None:
            setImage(ship["id"], x=ship["x"], y=ship["y"], angle=ship["angle"])

        # player bullets
        for b in bullets[:]:
            b["x"] = wrap(b["x"] + b["vx"] * DT)
            b["y"] = wrap(b["y"] + b["vy"] * DT)
            b["life"] -= 1
            setImage(b["id"], x=b["x"], y=b["y"])
            if b["life"] <= 0:
                removeImage(b["id"])
                bullets.remove(b)

        # asteroids
        for a in asteroids:
            a["x"] = wrap(a["x"] + a["vx"] * DT)
            a["y"] = wrap(a["y"] + a["vy"] * DT)
            a["angle"] += a["spin"] * DT
            setImage(a["id"], x=a["x"], y=a["y"], angle=a["angle"])

        # enemies: steer toward ship, thrust, shoot
        for e in enemies:
            desired = math.atan2(ship["y"] - e["y"], ship["x"] - e["x"])
            diff = angle_diff(desired, e["angle"])
            turn = max(-ENEMY_TURN_SPEED * DT, min(ENEMY_TURN_SPEED * DT, diff))
            e["angle"] += turn

            e["x"] = wrap(e["x"] + math.cos(e["angle"]) * ENEMY_SPEED * DT)
            e["y"] = wrap(e["y"] + math.sin(e["angle"]) * ENEMY_SPEED * DT)

            setImage(e["id"], x=e["x"], y=e["y"], angle=e["angle"])

            e["fire_timer"] -= 1
            dist = math.hypot(ship["x"] - e["x"], ship["y"] - e["y"])
            if e["fire_timer"] <= 0 and dist < ENEMY_FIRE_RANGE and abs(diff) < ENEMY_FIRE_ANGLE:
                shoot_enemy_bullet(e)
                e["fire_timer"] = ENEMY_FIRE_INTERVAL + random.randint(-15, 15)

        # enemy bullets
        for b in enemy_bullets[:]:
            b["x"] = wrap(b["x"] + b["vx"] * DT)
            b["y"] = wrap(b["y"] + b["vy"] * DT)
            b["life"] -= 1
            setImage(b["id"], x=b["x"], y=b["y"])
            if b["life"] <= 0:
                removeImage(b["id"])
                enemy_bullets.remove(b)

        # enemy spawning
        enemy_spawn_timer -= 1
        if enemy_spawn_timer <= 0 and len(enemies) < max_enemies():
            spawn_enemy()
            enemy_spawn_timer = max(60, ENEMY_SPAWN_BASE - wave * 12)

        # player bullet -> asteroid
        for b in bullets[:]:
            for a in asteroids[:]:
                if math.hypot(b["x"] - a["x"], b["y"] - a["y"]) < a["r"]:
                    asteroid_explosion(a)
                    split_asteroid(a)
                    removeImage(a["id"])
                    removeImage(b["id"])

                    if a in asteroids:
                        asteroids.remove(a)
                    if b in bullets:
                        bullets.remove(b)

                    points = 10
                    score += points
                    best_score = max(best_score, score)
                    setText(popup_text, x=a["x"], y=a["y"] - 2, text=f"+{points}")
                    popup_timer = 25
                    trigger_shake(2, 6)
                    break

        # player bullet -> enemy
        for b in bullets[:]:
            for e in enemies[:]:
                if math.hypot(b["x"] - e["x"], b["y"] - e["y"]) < ENEMY_SIZE:
                    enemy_explosion(e["x"], e["y"])
                    removeImage(e["id"])
                    removeImage(b["id"])

                    if e in enemies:
                        enemies.remove(e)
                    if b in bullets:
                        bullets.remove(b)

                    score += ENEMY_SCORE
                    best_score = max(best_score, score)
                    setText(popup_text, x=e["x"], y=e["y"] - 2, text=f"+{ENEMY_SCORE}")
                    popup_timer = 25
                    trigger_shake(3, 8)
                    break

        if not asteroids:
            start_wave()

        # ship collisions (asteroids, enemies, enemy bullets)
        if invincible_timer <= 0 and ship["id"] is not None:
            hit = False

            for a in asteroids:
                if math.hypot(ship["x"] - a["x"], ship["y"] - a["y"]) < a["r"] + SHIP_SIZE:
                    hit = True
                    break

            if not hit:
                for e in enemies[:]:
                    if math.hypot(ship["x"] - e["x"], ship["y"] - e["y"]) < ENEMY_SIZE + SHIP_SIZE:
                        enemy_explosion(e["x"], e["y"])
                        removeImage(e["id"])
                        enemies.remove(e)
                        hit = True
                        break

            if not hit:
                for b in enemy_bullets[:]:
                    if math.hypot(ship["x"] - b["x"], ship["y"] - b["y"]) < SHIP_SIZE:
                        removeImage(b["id"])
                        enemy_bullets.remove(b)
                        hit = True
                        break

            if hit:
                apply_ship_damage()

    # popup fade
    if popup_timer > 0:
        popup_timer -= 1
        if popup_timer == 0:
            setText(popup_text, text="")

    # wave banner fade
    if wave_msg_timer > 0:
        wave_msg_timer -= 1
        setText(wave_text, x=ship["x"], y=ship["y"] + 12)
        if wave_msg_timer == 0:
            setText(wave_text, text="")

    # particles
    for p in particles[:]:
        p["x"] += p["vx"] * DT
        p["y"] += p["vy"] * DT
        p["life"] -= 1
        size = (p["life"] / p["max"]) * 0.3
        setPoint(p["id"], x=p["x"], y=p["y"], size=max(size, 0.01))
        if p["life"] <= 0:
            removePoint(p["id"])
            particles.remove(p)

    # starfield twinkle
    for s in stars:
        s["phase"] += DT * 1.5
        tw = 0.75 + 0.25 * math.sin(s["phase"])
        setPoint(s["id"], size=s["base"] * tw)

    # HUD
    setText(
        stats,
        x=ship["x"],
        y=ship["y"] + 4,
        text=f"Lives: {max(lives,0)}   Wave: {wave}   Score: {score}   Best: {best_score}",
    )

    # camera with shake
    look_x = ship["x"] + math.cos(ship["angle"]) * 6
    look_y = ship["y"] + math.sin(ship["angle"]) * 6

    camera_x += (look_x - camera_x) * camera_lag
    camera_y += (look_y - camera_y) * camera_lag

    shake_x = 0
    shake_y = 0
    if shake_timer > 0:
        shake_timer -= 1
        shake_x = random.uniform(-shake_mag, shake_mag)
        shake_y = random.uniform(-shake_mag, shake_mag)
        shake_mag *= SHAKE_DECAY
    
    setCamera(300, camera_x + shake_x, camera_y + shake_y)

