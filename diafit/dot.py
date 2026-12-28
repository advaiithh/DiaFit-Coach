"""Dot, the app's own character: one of the 100 dots. Drawn as SVG images so the browser accepts them."""
import base64

FACES = {
    "hello": ('<circle cx="46" cy="56" r="5"/><circle cx="74" cy="56" r="5"/>', '<path d="M46 72q14 14 28 0" fill="none" stroke-width="5"/>', "wave"),
    "calm": ('<circle cx="46" cy="56" r="5"/><circle cx="74" cy="56" r="5"/>', '<path d="M49 74q11 8 22 0" fill="none" stroke-width="5"/>', "breathe"),
    "thinking": ('<circle cx="50" cy="50" r="5"/><circle cx="78" cy="50" r="5"/>', '<path d="M50 76h20" fill="none" stroke-width="5"/>', "tilt"),
    "worried": ('<circle cx="46" cy="58" r="6"/><circle cx="74" cy="58" r="6"/><path d="M36 46l14-6M84 46l-14-6" fill="none" stroke-width="5"/>',
                '<path d="M48 80q12-11 24 0" fill="none" stroke-width="5"/>', "shake"),
    "proud": ('<path d="M39 57q7-9 14 0M67 57q7-9 14 0" fill="none" stroke-width="5"/>', '<path d="M43 70q17 20 34 0z" fill="#fff"/>', "jump"),
}
MOVES = {
    "breathe": "@keyframes m{50%{transform:scale(1.04)}}#d{animation:m 3.5s ease-in-out infinite}",
    "tilt": "@keyframes m{50%{transform:rotate(8deg)}}#d{animation:m 3s ease-in-out infinite}",
    "shake": "@keyframes m{25%{transform:translateX(-3px)}75%{transform:translateX(3px)}}#d{animation:m .35s linear 4}",
    "jump": "@keyframes m{40%{transform:translateY(-14px)}}#d{animation:m .7s ease-in-out 3}",
    "wave": "@keyframes m{50%{transform:rotate(-28deg)}}#h{animation:m .7s ease-in-out 5;transform-box:fill-box;transform-origin:0% 100%}",
}


def svg(mood="calm", move=True, body="#4f93d2"):
    eyes, mouth, name = FACES[mood]
    css = f"@media (prefers-reduced-motion:no-preference){{{MOVES[name]}}}" if move else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 130"><style>#d{{transform-origin:60px 70px}}{css}</style>'
            f'<g id="d"><path d="M44 104v16h-9M76 104v16h9" fill="none" stroke="#14304a" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path id="h" d="M100 72l14-18" stroke="{body}" stroke-width="9" stroke-linecap="round"/>'
            f'<path d="M19 74L8 88" stroke="{body}" stroke-width="9" stroke-linecap="round"/>'
            f'<circle cx="60" cy="64" r="44" fill="{body}"/><g fill="#14304a" stroke="#14304a" stroke-width="0" stroke-linecap="round">{eyes}{mouth}</g></g></svg>')


def uri(mood="calm", move=True):
    return "data:image/svg+xml;base64," + base64.b64encode(svg(mood, move).encode()).decode()
