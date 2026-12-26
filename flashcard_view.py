"""A browser-animated flashcard. Flipping makes no AI or Python call."""

from html import escape
import re
from string import Template


def build_flashcard_html(front, back, position, total, video_id, title, theme="light"):
    valid_id = bool(re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id or ""))
    image = (
        '<img src="https://i.ytimg.com/vi/' + video_id
        + '/hqdefault.jpg" alt="Lecture thumbnail" '
        'onerror="this.hidden=true;this.nextElementSibling.hidden=false;">'
        '<div class="fallback" hidden>Lecture image unavailable</div>'
        if valid_id else '<div class="fallback">Your lecture · revision card</div>'
    )
    return Template(_TEMPLATE).substitute(
        front=escape(str(front)), back=escape(str(back)),
        position=int(position) + 1, total=int(total), image=image,
        title=escape(str(title)),
        theme="dark" if theme == "dark" else "light",
    )


def render_flashcard(front, back, position, total, video_id, title, theme="light"):
    import streamlit as st

    st.iframe(
        build_flashcard_html(front, back, position, total, video_id, title, theme),
        height=610,
        alt="Interactive lecture flashcard with question and answer",
    )


_TEMPLATE = r'''<!doctype html>
<html lang="en" data-theme="$theme"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{color-scheme:only light;--ink:#242820;--front:#fff4c2;--back:#e4edcf;
--border:#a99a66;--back-border:#8d9f72;--muted:#606553;--label:#6e5838;
--fallback:#f5e8b0;--divider:#24282020;--shadow:#242820}
:root[data-theme="dark"]{color-scheme:dark;--ink:#f2efe4;--front:#343024;
--back:#273b2c;--border:#8c7a45;--back-border:#6f9677;--muted:#c0c8b9;
--label:#e9ce8a;--fallback:#2e2a20;--divider:#f2efe430;--shadow:#080d09}
*{box-sizing:border-box}body{margin:0;padding:10px 12px 16px;
font-family:system-ui,sans-serif;color:var(--ink);background:transparent}
.deck{max-width:720px;margin:auto}.meta{display:flex;justify-content:space-between;
gap:12px;font:700 11px monospace;letter-spacing:.1em;margin:0 0 14px}
.scene{perspective:1300px}.card{position:relative;height:470px;
transform-style:preserve-3d;transition:transform .65s cubic-bezier(.22,.8,.25,1)}
.card.flipped{transform:rotateY(180deg)}
.face{position:absolute;inset:0;display:flex;flex-direction:column;
border:1px solid var(--border);border-radius:22px;background:var(--front);
box-shadow:5px 7px 0 var(--shadow);backface-visibility:hidden;
-webkit-backface-visibility:hidden;overflow:hidden}
.back{transform:rotateY(180deg);background:var(--back);border-color:var(--back-border)}
.picture{margin:0;padding:14px 14px 0}.picture img{display:block;width:100%;
height:178px;object-fit:contain;border-radius:12px;background:#1c211b}
.fallback{height:178px;display:grid;place-items:center;border:1px dashed var(--border);
border-radius:12px;font:13px monospace;background:var(--fallback)}
[hidden]{display:none!important}.body{padding:20px 26px;flex:1;min-height:0;
overflow:auto;overscroll-behavior:contain}.eyebrow{font:700 11px monospace;
letter-spacing:.15em;color:var(--label);margin:0 0 12px}
.text{font-size:clamp(19px,3vw,25px);font-weight:600;line-height:1.5;
margin:0;white-space:pre-wrap;overflow-wrap:anywhere}
.back .text{font-size:clamp(18px,2.8vw,23px);font-weight:500}
.source{padding:12px 26px;border-top:1px solid var(--divider);font-size:11px;
white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.controls{display:flex;align-items:center;justify-content:space-between;
gap:12px;margin-top:22px}.hint{font-size:12px;color:var(--muted)}
button{border:1px solid #242820;border-radius:10px;padding:12px 20px;
background:#c04727;color:#fff;font:700 14px system-ui;cursor:pointer;
box-shadow:3px 3px 0 var(--shadow);transition:transform .15s,box-shadow .15s}
button:hover{transform:translate(-1px,-2px);box-shadow:4px 5px 0 var(--shadow)}
button:active{transform:translate(3px,3px);box-shadow:none}
button:focus-visible{outline:3px solid var(--ink);outline-offset:5px}
@media(prefers-reduced-motion:reduce){.card,button{transition:none}}
@media(max-width:420px){.body{padding:16px}.controls{align-items:flex-start}
.hint{max-width:125px}.source{padding:12px 16px}}
</style></head><body>
<main class="deck">
<div class="meta"><span>CARD $position / $total</span>
<span id="side" role="status" aria-live="polite">QUESTION</span></div>
<div class="scene"><div class="card" id="card">
<section class="face front" id="front" aria-label="Question">
<figure class="picture">$image</figure>
<div class="body"><p class="eyebrow">THINK BEFORE YOU FLIP</p>
<p class="text">$front</p></div><footer class="source">$title</footer></section>
<section class="face back" id="back" aria-label="Answer" aria-hidden="true" inert>
<div class="body"><p class="eyebrow">THE IDEA, UNPACKED</p>
<p class="text">$back</p></div><footer class="source">$title</footer></section>
</div></div>
<div class="controls"><button id="flip" type="button" aria-controls="card"
aria-pressed="false">Reveal answer ↻</button>
<span class="hint">Pause. Recall. Then reveal.</span></div>
</main>
<script>
const card=document.getElementById('card');
const button=document.getElementById('flip');
const front=document.getElementById('front');
const back=document.getElementById('back');
let flipped=false;
button.addEventListener('click',()=>{
 flipped=!flipped;
 card.classList.toggle('flipped',flipped);
 button.setAttribute('aria-pressed',String(flipped));
 button.textContent=flipped?'Show question ↶':'Reveal answer ↻';
 document.getElementById('side').textContent=flipped?'ANSWER':'QUESTION';
 front.setAttribute('aria-hidden',String(flipped));front.inert=flipped;
 back.setAttribute('aria-hidden',String(!flipped));back.inert=!flipped;
});
</script></body></html>'''
