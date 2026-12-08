# Pixel Sky Defender - Android edition
# Built with Kivy. Touch and drag anywhere in the lower play area to move.
# The aircraft fires automatically. 150 levels, with a boss every 10 levels.

import random
import math
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.widget import Widget
from kivy.uix.label import Label

Window.clearcolor = (0.025, 0.035, 0.08, 1)


class SkyGame(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.state = "menu"
        self.level, self.score, self.lives = 1, 0, 3
        self.player_x = self.player_y = 0
        self.bullets, self.enemy_bullets, self.enemies = [], [], []
        self.stars = [(random.random(), random.random(), random.choice([1, 1.5, 2])) for _ in range(65)]
        self.spawned, self.wave_total = 0, 6
        self.spawn_clock = self.shot_clock = self.banner = 0
        self.boss_spawned = False
        self.hud = Label(text="", size_hint=(None, None), font_size=dp(16),
                         color=(1, 1, 1, 1), halign="left", valign="middle")
        self.add_widget(self.hud)
        self.overlay = Label(text="", font_size=dp(26), bold=True,
                             color=(0.9, 0.96, 1, 1), halign="center",
                             valign="middle", size_hint=(1, 0.45),
                             pos_hint={"center_x": 0.5, "center_y": 0.52})
        self.add_widget(self.overlay)
        Clock.schedule_interval(self.update, 1 / 60)
        self.bind(size=self.on_resize, pos=self.on_resize)

    def on_resize(self, *args):
        self.hud.pos = (dp(10), self.height - dp(42))
        self.hud.size = (self.width - dp(20), dp(34))
        if self.player_x == 0:
            self.player_x, self.player_y = self.width / 2, self.height * 0.17

    def start_game(self):
        self.state = "playing"
        self.level, self.score, self.lives = 1, 0, 3
        self.bullets.clear()
        self.enemy_bullets.clear()
        self.enemies.clear()
        self.spawned, self.wave_total = 0, 6
        self.spawn_clock = self.shot_clock = 0
        self.boss_spawned = False
        self.player_x, self.player_y = self.width / 2, self.height * 0.17
        self.banner = 2.0

    def next_level(self):
        if self.level >= 150:
            self.state = "win"
            return
        self.level += 1
        self.wave_total = min(6 + self.level * 2, 30)
        self.spawned, self.spawn_clock = 0, 0.8
        self.bullets.clear()
        self.enemy_bullets.clear()
        self.banner = 2.0
        self.boss_spawned = False

    def on_touch_down(self, touch):
        if self.state != "playing":
            self.start_game()
        else:
            self.move_player(touch.pos)
        return True

    def on_touch_move(self, touch):
        if self.state == "playing":
            self.move_player(touch.pos)
        return True

    def on_touch_up(self, touch):
        return True

    def move_player(self, pos):
        self.player_x = max(dp(18), min(self.width - dp(18), pos[0]))
        self.player_y = max(dp(48), min(self.height * 0.58, pos[1]))

    def add_enemy(self, boss=False):
        w = dp(48 if boss else 30)
        hp = max(1, self.level // 12 + 1) * (12 if boss else 1)
        self.enemies.append({
            "x": random.uniform(w, max(w + 1, self.width - w)),
            "y": self.height + dp(30), "hp": hp, "maxhp": hp, "boss": boss,
            "speed": dp((42 + self.level * 1.8) * (0.65 if boss else 1)),
            "phase": random.random() * math.tau, "shoot": random.uniform(1, 2),
            "w": w, "h": dp(34 if boss else 24)
        })

    def update(self, dt):
        dt = min(dt, 0.04)
        for i, (sx, sy, speed) in enumerate(self.stars):
            sy -= speed * dt * 0.12
            if sy < 0:
                sy, sx = 1, random.random()
            self.stars[i] = (sx, sy, speed)

        if self.state == "playing":
            self.banner = max(0, self.banner - dt)
            self.shot_clock -= dt
            if self.shot_clock <= 0:
                self.bullets.append([self.player_x, self.player_y + dp(22)])
                self.shot_clock = 0.22

            self.spawn_clock -= dt
            if self.spawned < self.wave_total and self.spawn_clock <= 0:
                self.add_enemy()
                self.spawned += 1
                self.spawn_clock = max(0.25, 0.9 - self.level * 0.004)

            if self.level % 10 == 0 and self.spawned >= self.wave_total and not self.boss_spawned and not any(e["boss"] for e in self.enemies):
                self.add_enemy(True)
                self.boss_spawned = True

            for b in self.bullets[:]:
                b[1] += dp(430) * dt
                if b[1] > self.height + dp(10):
                    self.bullets.remove(b)

            for b in self.enemy_bullets[:]:
                b[1] -= dp(230 + self.level * 1.2) * dt
                if b[1] < -dp(10):
                    self.enemy_bullets.remove(b)
                elif math.hypot(b[0] - self.player_x, b[1] - self.player_y) < dp(20):
                    self.enemy_bullets.remove(b)
                    self.hit_player()

            for e in self.enemies[:]:
                e["y"] -= e["speed"] * dt
                e["x"] += math.sin(Clock.get_time() * 2 + e["phase"]) * dp(20) * dt
                e["shoot"] -= dt
                if e["shoot"] <= 0 and e["y"] < self.height:
                    self.enemy_bullets.append([e["x"], e["y"] - e["h"] / 2])
                    e["shoot"] = 0.7 if e["boss"] else max(0.8, 2 - self.level * 0.006)
                if e["y"] < -dp(35):
                    self.enemies.remove(e)
                    if not e["boss"]:
                        self.hit_player()
                    continue
                if math.hypot(e["x"] - self.player_x, e["y"] - self.player_y) < (e["w"] + dp(12)) / 2:
                    self.enemies.remove(e)
                    self.hit_player()
                    continue
                for b in self.bullets[:]:
                    if abs(b[0] - e["x"]) < e["w"] / 2 and abs(b[1] - e["y"]) < e["h"] / 2:
                        e["hp"] -= 1
                        if b in self.bullets:
                            self.bullets.remove(b)
                        if e["hp"] <= 0:
                            self.score += 250 if e["boss"] else 10 + self.level
                            self.enemies.remove(e)
                        break

            if self.lives <= 0:
                self.state = "gameover"
            elif self.spawned >= self.wave_total and not self.enemies:
                self.next_level()
        self.draw_scene()

    def hit_player(self):
        self.lives -= 1
        if self.lives <= 0:
            self.state = "gameover"

    def draw_scene(self):
        self.canvas.clear()
        with self.canvas:
            Color(0.025, 0.035, 0.08, 1)
            Rectangle(pos=self.pos, size=self.size)
            for sx, sy, size in self.stars:
                Color(0.42, 0.55, 0.78, 1)
                Rectangle(pos=(self.x + sx * self.width, self.y + sy * self.height), size=(dp(size), dp(size)))
            for x, y in self.bullets:
                Color(0.25, 0.9, 1, 1)
                Rectangle(pos=(x - dp(2), y), size=(dp(4), dp(12)))
            for x, y in self.enemy_bullets:
                Color(1, 0.48, 0.2, 1)
                Rectangle(pos=(x - dp(3), y), size=(dp(6), dp(10)))
            for e in self.enemies:
                x, y, w, h = e["x"], e["y"], e["w"], e["h"]
                if e["boss"]:
                    Color(0.65, 0.35, 0.95, 1)
                else:
                    Color(0.92, 0.22, 0.3, 1)
                Rectangle(pos=(x - w / 2, y - h / 2), size=(w, h * 0.55))
                Rectangle(pos=(x - w * 0.72, y - h * 0.12), size=(w * 1.44, h * 0.24))
                Color(1, 0.78, 0.25, 1)
                Rectangle(pos=(x - dp(4), y - h / 2 - dp(3)), size=(dp(8), dp(5)))
                if e["boss"]:
                    Color(0.9, 0.15, 0.2, 1)
                    Rectangle(pos=(x - w / 2, y + h / 2 + dp(5)), size=(w, dp(5)))
                    Color(0.25, 0.9, 0.5, 1)
                    Rectangle(pos=(x - w / 2, y + h / 2 + dp(5)), size=(w * e["hp"] / e["maxhp"], dp(5)))
            if self.state == "playing":
                x, y = self.player_x, self.player_y
                Color(0.9, 0.96, 1, 1)
                Rectangle(pos=(x - dp(5), y - dp(13)), size=(dp(10), dp(38)))
                Color(0.15, 0.78, 0.95, 1)
                Rectangle(pos=(x - dp(23), y - dp(5)), size=(dp(46), dp(12)))
                Rectangle(pos=(x - dp(13), y - dp(19)), size=(dp(26), dp(9)))
                Color(1, 0.82, 0.25, 1)
                Rectangle(pos=(x - dp(4), y - dp(25)), size=(dp(8), dp(7)))

        self.hud.text = f"LEVEL {self.level}/150     SCORE {self.score}     LIVES {self.lives}"
        if self.state == "menu":
            self.overlay.text = "PIXEL SKY DEFENDER\n\n150 LEVELS • BOSS FIGHTS\n\nTAP TO START\n\nDrag your finger to move"
        elif self.state == "gameover":
            self.overlay.text = f"GAME OVER\n\nLevel reached: {self.level}\nScore: {self.score}\n\nTAP TO PLAY AGAIN"
        elif self.state == "win":
            self.overlay.text = f"YOU CLEARED THE SKY!\n\nAll 150 levels completed\nScore: {self.score}\n\nTAP TO PLAY AGAIN"
        elif self.banner > 0:
            self.overlay.text = f"LEVEL {self.level}" + ("\nBOSS WAVE!" if self.level % 10 == 0 else "")
        else:
            self.overlay.text = ""


class PixelSkyApp(App):
    def build(self):
        self.title = "Pixel Sky Defender"
        return SkyGame()


if __name__ == "__main__":
    PixelSkyApp().run()
