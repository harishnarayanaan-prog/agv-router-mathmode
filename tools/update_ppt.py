"""Update P11_AGV_Routing_Presentation.pptx with verified PDF & repo content without changing the 10-slide layout."""
from pptx import Presentation
from pptx.util import Inches, Pt


def set_shape_paragraphs(shape, lines):
    """Replace paragraphs in shape.text_frame while preserving the first paragraph/run font styling."""
    tf = shape.text_frame
    p0 = tf.paragraphs[0]
    r0 = p0.runs[0] if p0.runs else None
    font_name = r0.font.name if r0 else None
    font_size = r0.font.size if r0 else None
    font_color = r0.font.color.rgb if (r0 and r0.font.color and r0.font.color.type == 1) else None
    font_bold = r0.font.bold if r0 else None

    # Clear extra paragraphs
    while len(tf.paragraphs) > 1:
        p = tf.paragraphs[-1]._p
        p.getparent().remove(p)

    for idx, text in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.text = ""
        run = p.add_run()
        run.text = text
        if font_name:
            run.font.name = font_name
        if font_size:
            run.font.size = font_size
        if font_color:
            run.font.color.rgb = font_color
        if font_bold is not None:
            run.font.bold = font_bold


def main():
    in_path = "docs/P11_AGV_Routing_Presentation.pptx"
    out_path = "docs/P11_AGV_Routing_Presentation_Updated.pptx"
    prs = Presentation(in_path)

    # Slide 1: add project page link in shape[5]
    s1 = prs.slides[0]
    set_shape_paragraphs(s1.shapes[5], [
        "Live demo (3D): harishnarayanaan-prog.github.io/agv-router-mathmode  ·  Project page: .../project.html"
    ])

    # Slide 2: add 32% combined cost note in shape[62]
    s2 = prs.slides[1]
    set_shape_paragraphs(s2.shapes[62], [
        "Same distance. L-route is 38% faster, uses 25% less energy, and is 32% cheaper in combined cost (toy parameters). Orange dots = turns."
    ])

    # Slide 3: Fundamentals (crisp, accurate)
    s3 = prs.slides[2]
    set_shape_paragraphs(s3.shapes[6], [
        "Vertices V are junctions or cells; directed edges E are corridors with length d and heading φ.",
        "",
        "A route is a path in G = (V, E). Its total cost is the sum of its edge costs."
    ])
    set_shape_paragraphs(s3.shapes[10], [
        "Dijkstra finds shortest paths in O((|V|+|E|) log |V|). A* speeds it up using f = g + h.",
        "",
        "If h never overestimates (admissible) and obeys the triangle rule (consistent), A* is exact."
    ])
    set_shape_paragraphs(s3.shapes[14], [
        "A differential-drive AGV stops, rotates, and restarts at turns—costing time and battery.",
        "",
        "State is (vertex, heading, time) so turns and collisions are both priced."
    ])

    # Slide 4: Math model + exact switching thresholds & convexity
    s4 = prs.slides[3]
    set_shape_paragraphs(s4.shapes[8], [
        "•  Time: drive d/q, rotate Δθ/ω, plus stop-start delay t_stop on turns.",
        "•  Energy: speed-squared loss (a₀ + a₂q²)d plus rotation βΔθ and stop-start γ.",
        "•  Convexity & thresholds: E(1/v) is strictly convex; speed switches at w_e/w_t = 0.298 and 1.042 (do not round q*!).",
        "•  Checked: A* planner matched the exact threshold speed on 7/7 w_e values."
    ])

    # Slide 5: Lemmas 1, 2, 3 & exact 2ab/(a+b) turns
    s5 = prs.slides[4]
    set_shape_paragraphs(s5.shapes[6], [
        "Lemmas 1 & 2: h(v, θ) is exact static cost-to-go (m = 1). Since congestion m ≥ 1 and waits ≥ 0, real cost ≥ static cost.",
        "",
        "Thus h is admissible & consistent. Checked: 14,400 cases, 0 violations; A* matched h within 1.4e-14."
    ])
    set_shape_paragraphs(s5.shapes[10], [
        "Lemma 3: LB = Σ h(start_i, θ_i) ≤ C_OPT ≤ C_PP, so optimality gap ≤ (C_PP − LB) / LB without a MILP.",
        "",
        "Best-of-10 bound: 2.65% (N=4) to 6.97% (N=10). Paired K=1 is +2.4 to +3.6 pp worse."
    ])
    set_shape_paragraphs(s5.shapes[14], [
        "A random shortest path with a right and b up steps averages 2ab/(a+b) turns (standard identity).",
        "",
        "On a 10×10 grid (a=b=9) that is 9 turns vs 1 for an L-route. Brute-force matched 8/8 pairs."
    ])

    # Slide 6: Many robots, no collisions + PP incompleteness note
    s6 = prs.slides[5]
    set_shape_paragraphs(s6.shapes[3], [
        "•  Time-expanded graph: state (v, θ, t) turns time-varying costs into fixed edge weights (no FIFO needed).",
        "•  Reservation table forbids vertex, swap, follower, and goal-parking conflicts.",
        "•  Prioritised planning is incomplete: a 4-vertex corridor with siding fails for both orders (8/8 K=1 failures at N=10 had start crossed earlier).",
        "•  Best of 10 random priority orders rescues 30/30 instances (8×8, N=4..10)."
    ])

    # Slide 7: How we built it (Flowchart + 3D/2D Computational Pipeline)
    s7 = prs.slides[6]
    set_shape_paragraphs(s7.shapes[16], [
        "Measure & replan",
        "Score J, gap bound; click cell to replan"
    ])
    set_shape_paragraphs(s7.shapes[17], [
        "•  State space: ≤ 4|V|T_max states per AGV; backward Dijkstra h(v, θ) cached once per goal.",
        "•  3D & 2D Web Demo (Three.js, zero server): Space-Time (x,y,t) view, speed-coloured trails, live gap HUD, click-to-block replanning.",
        "•  Verified parity: 37/39 JS–Python cases pass within 1e-6 (13/13 Proposed, 13/13 B2). Runtime: 0.30s (K=1) / 1.21s (K=10) at N=20 on 12×12."
    ])

    # Slide 8: Results (exact Phase 1 numbers)
    s8 = prs.slides[7]
    set_shape_paragraphs(s8.shapes[4], [
        "•  Turn awareness (F vs E): cuts J by +3.14% (8×8) to +4.70% (10×10); fair-wait B1 (G vs E) is +4.40% to +5.47% worse.",
        "•  Best of 10 orders (D vs A): K=1 is +3.00% to +3.66% worse and solves fewer (21/30 vs 29/30 at N=14).",
        "•  Speed + energy (E vs A): +2.09% (8×8) and +1.63% (10×10).",
        "•  Negative result: optional congestion penalty gave no one-shot benefit (-0.08% to -0.18%; κ=2 hurt on 14×9 warehouse)."
    ])

    # Slide 9: How it helps the robots and the company
    s9 = prs.slides[8]
    set_shape_paragraphs(s9.shapes[6], [
        "•  Fewer stop-rotate-restart cycles: 17%–26% fewer turns than distance-only routing.",
        "•  Speed choice dial: drive fast (0.7 m/s) or save battery (0.3 m/s) via exact thresholds.",
        "•  Collision-free by construction (vertex, swap, follower, and parking reservations).",
        "•  Live replanning around blocked aisles in a fraction of a second."
    ])
    set_shape_paragraphs(s9.shapes[10], [
        "•  Lower time and energy cost: 3.1%–6.4% lower weighted cost J vs distance-only.",
        "•  Certified quality bound: (C_PP − LB)/LB bounds optimality gap without a MILP solver.",
        "•  Scales cleanly: ~1.2 s for 20 AGVs (K=10) on a 12×12 grid.",
        "•  Software-only: runs in Python and browser 3D/2D on existing maps."
    ])

    # Slide 10: Honest limits + QR code in footer
    s10 = prs.slides[9]
    set_shape_paragraphs(s10.shapes[6], [
        "•  Simulation only; physical parameters are assumed (no real AGV calibration yet).",
        "•  Evaluated under proposed objective J (neutral metrics & fair-B1 also reported).",
        "•  Priority planning is incomplete (corridor counterexample); certified gap is an upper bound.",
        "•  Optional congestion penalty showed no one-shot benefit; strong κ hurt."
    ])
    # Shrink footer text box slightly to fit QR code on the right
    s10.shapes[8].width = Inches(7.50)
    set_shape_paragraphs(s10.shapes[8], [
        "Live 3D Demo: harishnarayanaan-prog.github.io/agv-router-mathmode/",
        "Project & Math: harishnarayanaan-prog.github.io/agv-router-mathmode/project.html",
        "Code: github.com/harishnarayanaan-prog/agv-router-mathmode"
    ])
    s10.shapes.add_picture("docs/qr_demo.png", Inches(8.52), Inches(3.98), width=Inches(0.88), height=Inches(0.88))

    prs.save(out_path)
    print("Saved:", out_path)


if __name__ == "__main__":
    main()
