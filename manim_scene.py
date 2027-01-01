from manim import *
class OrbitDiagram(Scene):
    def construct(self):
        self.camera.background_color='#0c1727'
        orbit=Ellipse(width=8,height=4,color=TEAL_A).rotate(PI/10)
        hub=Dot(radius=.32,color=GOLD)
        body=Dot(orbit.get_start(),radius=.13,color=WHITE)
        radius=always_redraw(lambda:Line(ORIGIN,body.get_center(),color=GOLD_E,stroke_width=2))
        self.play(Create(orbit),FadeIn(hub),run_time=1)
        self.add(radius,body)
        self.play(MoveAlongPath(body,orbit),rate_func=linear,run_time=4)
