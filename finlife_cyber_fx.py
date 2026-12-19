import re
import streamlit as st

FINLIFE_3D_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@600;700&display=swap');

html body .stApp {
    background: #040718 !important;
    background-image: none !important;
    overflow-x: hidden !important;
}

html body [data-testid="stAppViewContainer"],
html body [data-testid="stMain"],
html body section[data-testid="stMain"],
html body section.main {
    background: transparent !important;
    background-image: none !important;
}

html body header[data-testid="stHeader"] {
    background: transparent !important;
    backdrop-filter: none !important;
}

html body [data-testid="stMainBlockContainer"],
html body .block-container {
    position: relative !important;
    z-index: 1 !important;
    background: transparent !important;
}

div[data-testid="stElementContainer"]:has(.fl-scene),
div.element-container:has(.fl-scene) {
    position: fixed !important;
    top: 0 !important;
    left: 0 !important;
    width: 0 !important;
    height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    border: none !important;
    z-index: 0 !important;
    overflow: visible !important;
    pointer-events: none !important;
}

.fl-scene {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    z-index: 0;
    pointer-events: none;
    overflow: hidden;
    background:
        radial-gradient(ellipse at 50% 62%, rgba(56, 189, 248, 0.22) 0%, rgba(124, 58, 237, 0.22) 34%, rgba(4, 7, 24, 0.98) 78%),
        linear-gradient(180deg, #030616 0%, #07102c 44%, #131146 62%, #05081a 100%);
}

.fl-fx-layer {
    position: absolute;
    inset: 0;
    opacity: __FX_OPACITY__;
}

.fl-orb {
    position: absolute;
    border-radius: 50%;
    filter: blur(78px);
    opacity: 0.42;
}
.fl-orb-cyan {
    width: 44vw;
    height: 44vw;
    left: -10vw;
    top: 4vh;
    background: radial-gradient(circle, #00e5ff 0%, transparent 68%);
    animation: flOrbA 12s ease-in-out infinite;
}
.fl-orb-pink {
    width: 42vw;
    height: 42vw;
    right: -10vw;
    top: 10vh;
    background: radial-gradient(circle, #c026d3 0%, transparent 68%);
    animation: flOrbB 14s ease-in-out infinite;
}
.fl-orb-emerald {
    width: 34vw;
    height: 30vw;
    left: 28vw;
    bottom: 22vh;
    background: radial-gradient(ellipse, #10b981 0%, transparent 70%);
    opacity: 0.24;
    animation: flOrbA 16s ease-in-out infinite reverse;
}
.fl-orb-floor {
    width: 72vw;
    height: 28vh;
    left: 14vw;
    bottom: -8vh;
    background: radial-gradient(ellipse, rgba(0, 229, 255, 0.34) 0%, rgba(168, 85, 247, 0.24) 48%, transparent 74%);
    filter: blur(48px);
    opacity: 0.8;
}
@keyframes flOrbA {
    0%, 100% { transform: translate(0, 0) scale(1); }
    50% { transform: translate(3.5vw, 2.5vh) scale(1.1); }
}
@keyframes flOrbB {
    0%, 100% { transform: translate(0, 0) scale(1); }
    50% { transform: translate(-3.5vw, -2vh) scale(1.08); }
}

.fl-sun-wrap {
    position: absolute;
    left: 50%;
    bottom: 36vh;
    transform: translateX(-50%);
    width: 310px;
    height: 155px;
    overflow: hidden;
    opacity: 0.62;
    z-index: 1;
}
.fl-sun {
    width: 310px;
    height: 310px;
    border-radius: 50%;
    background:
        repeating-linear-gradient(180deg, transparent 0px, transparent 15px, #0b1033 15px, #0b1033 21px),
        linear-gradient(180deg, #67e8f9 0%, #38bdf8 30%, #8b5cf6 58%, #ec4899 100%);
    box-shadow: 0 0 90px rgba(56, 189, 248, 0.55), 0 0 140px rgba(192, 38, 211, 0.42);
    animation: flSunPulse 6s ease-in-out infinite;
}
@keyframes flSunPulse {
    0%, 100% { filter: brightness(0.95); }
    50% { filter: brightness(1.18); }
}

.fl-horizon-flare {
    position: absolute;
    left: 50%;
    bottom: 32vh;
    transform: translateX(-50%);
    width: 88vw;
    height: 18vh;
    background: radial-gradient(ellipse at 50% 60%, rgba(0, 229, 255, 0.36) 0%, rgba(168, 85, 247, 0.28) 40%, transparent 74%);
    filter: blur(26px);
    z-index: 1;
}

.fl-skyline {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 36vh;
    width: 100%;
    height: 205px;
    opacity: 0.88;
    z-index: 2;
}

.fl-mountains {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 36vh;
    width: 100%;
    height: 112px;
    opacity: 0.86;
    z-index: 3;
}

.fl-grid-wrap {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    height: 36vh;
    perspective: 265px;
    perspective-origin: 50% 0%;
    overflow: hidden;
    z-index: 2;
    background: linear-gradient(180deg, rgba(19, 13, 62, 0.92) 0%, rgba(7, 11, 36, 0.96) 44%, rgba(3, 5, 18, 0.99) 100%);
}
.fl-grid-plane {
    position: absolute;
    left: -200%;
    right: -200%;
    bottom: 0;
    height: 320%;
    transform-origin: 50% 100%;
    transform: rotateX(68deg);
    background-image:
        linear-gradient(to right, rgba(0, 229, 255, 0.72) 2.5px, transparent 2.5px),
        linear-gradient(to bottom, rgba(192, 38, 211, 0.78) 2.5px, transparent 2.5px);
    background-size: 92px 68px;
    animation: flGridDrive 2.2s linear infinite;
    filter: drop-shadow(0 0 5px rgba(0, 229, 255, 0.48));
    z-index: 1;
}
@keyframes flGridDrive {
    0% { background-position: 0px 0px; }
    100% { background-position: 0px 68px; }
}

.fl-sun-reflect {
    position: absolute;
    left: 50%;
    top: 0;
    transform: translateX(-50%);
    width: 440px;
    height: 100%;
    z-index: 2;
    background:
        repeating-linear-gradient(180deg, rgba(56, 189, 248, 0.22) 0px, rgba(192, 38, 211, 0.28) 6px, transparent 6px, transparent 14px),
        radial-gradient(ellipse at 50% 0%, rgba(56, 189, 248, 0.46) 0%, rgba(168, 85, 247, 0.22) 48%, transparent 78%);
    -webkit-mask-image: linear-gradient(180deg, rgba(0,0,0,0.92) 0%, rgba(0,0,0,0.45) 55%, transparent 100%);
    mask-image: linear-gradient(180deg, rgba(0,0,0,0.92) 0%, rgba(0,0,0,0.45) 55%, transparent 100%);
    filter: blur(4px);
    animation: flReflectShimmer 3.6s ease-in-out infinite;
}
@keyframes flReflectShimmer {
    0%, 100% { opacity: 0.65; transform: translateX(-50%) scaleX(1); }
    50% { opacity: 0.96; transform: translateX(-50%) scaleX(1.08); }
}

.fl-highway-svg {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    z-index: 3;
    opacity: 0.88;
}
.fl-rail-pulse {
    stroke-dasharray: 46 95;
    animation: flRailFlow 1.9s linear infinite;
}
@keyframes flRailFlow {
    0% { stroke-dashoffset: 141; }
    100% { stroke-dashoffset: 0; }
}

.fl-grid-vignette {
    position: absolute;
    inset: 0;
    z-index: 4;
    background:
        linear-gradient(90deg, rgba(3, 6, 22, 0.72) 0%, transparent 20%, transparent 80%, rgba(3, 6, 22, 0.72) 100%),
        linear-gradient(180deg, rgba(0, 229, 255, 0.14) 0%, transparent 22%, transparent 80%, rgba(3, 5, 18, 0.56) 100%);
}

.fl-horizon-glow {
    position: absolute;
    left: 0;
    right: 0;
    bottom: calc(36vh - 2px);
    height: 3.5px;
    z-index: 5;
    background: linear-gradient(90deg, transparent 0%, #c026d3 18%, #ffffff 50%, #00e5ff 82%, transparent 100%);
    box-shadow: 0 0 12px #ffffff, 0 0 26px #00e5ff, 0 0 54px rgba(192, 38, 211, 0.7);
    animation: flHorizonPulse 4.2s ease-in-out infinite;
}
@keyframes flHorizonPulse {
    0%, 100% { opacity: 0.8; }
    50% { opacity: 1; filter: brightness(1.22); }
}

.fl-radar-wave {
    position: absolute;
    left: 50%;
    bottom: 36vh;
    width: 80px;
    height: 2px;
    border-radius: 50%;
    border: 2px solid #00e5ff;
    box-shadow: 0 0 16px #00e5ff;
    transform: translateX(-50%);
    z-index: 4;
    animation: flRadarExpand 5.2s ease-out infinite;
}
@keyframes flRadarExpand {
    0% { width: 80px; height: 2px; opacity: 0.85; }
    100% { width: 96vw; height: 6px; opacity: 0; }
}

.fl-shooting-star {
    position: absolute;
    height: 2px;
    border-radius: 999px;
    opacity: 0;
    z-index: 4;
}
.fl-shooting-star.s1 {
    top: 18vh;
    left: -180px;
    width: 170px;
    background: linear-gradient(90deg, transparent 0%, #00e5ff 78%, #ffffff 100%);
    box-shadow: 0 0 12px #00e5ff;
    animation: flMeteor 8.5s linear infinite;
}
.fl-shooting-star.s2 {
    bottom: 40vh;
    right: -200px;
    width: 190px;
    background: linear-gradient(270deg, transparent 0%, #34d399 78%, #ffffff 100%);
    box-shadow: 0 0 12px #34d399;
    animation: flMeteorRev 10.5s linear infinite 3s;
}
@keyframes flMeteor {
    0% { transform: translateX(0); opacity: 0; }
    6% { opacity: 0.9; }
    24% { opacity: 0.85; }
    30% { transform: translateX(130vw); opacity: 0; }
    100% { transform: translateX(130vw); opacity: 0; }
}
@keyframes flMeteorRev {
    0% { transform: translateX(0); opacity: 0; }
    6% { opacity: 0.82; }
    26% { opacity: 0.82; }
    34% { transform: translateX(-130vw); opacity: 0; }
    100% { transform: translateX(-130vw); opacity: 0; }
}

.fl-cube-wrap {
    position: absolute;
    perspective: 700px;
    z-index: 5;
    opacity: 0.56;
}
.fl-cube-wrap.c-right { right: 3.5vw; top: 18vh; }
.fl-cube-wrap.c-left { left: 2.2vw; bottom: 26vh; opacity: 0.44; }
.fl-cube {
    position: relative;
    width: 56px;
    height: 56px;
    transform-style: preserve-3d;
    animation: flCubeSpin 14s linear infinite;
}
.fl-cube.c-sm {
    width: 44px;
    height: 44px;
    animation: flCubeSpinAlt 18s linear infinite;
}
.fl-face {
    position: absolute;
    width: 56px;
    height: 56px;
    border: 1.6px solid rgba(0, 229, 255, 0.72);
    background: linear-gradient(135deg, rgba(0, 229, 255, 0.14), rgba(192, 38, 211, 0.10));
    box-shadow: inset 0 0 14px rgba(0, 229, 255, 0.25), 0 0 10px rgba(0, 229, 255, 0.25);
}
.fl-cube.c-sm .fl-face {
    width: 44px;
    height: 44px;
    border-color: rgba(52, 211, 153, 0.72);
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.14), rgba(56, 189, 248, 0.10));
}
.fl-face.f-front { transform: translateZ(28px); }
.fl-face.f-back { transform: rotateY(180deg) translateZ(28px); }
.fl-face.f-right { transform: rotateY(90deg) translateZ(28px); }
.fl-face.f-left { transform: rotateY(-90deg) translateZ(28px); }
.fl-face.f-top { transform: rotateX(90deg) translateZ(28px); }
.fl-face.f-bottom { transform: rotateX(-90deg) translateZ(28px); }
.fl-cube.c-sm .fl-face.f-front { transform: translateZ(22px); }
.fl-cube.c-sm .fl-face.f-back { transform: rotateY(180deg) translateZ(22px); }
.fl-cube.c-sm .fl-face.f-right { transform: rotateY(90deg) translateZ(22px); }
.fl-cube.c-sm .fl-face.f-left { transform: rotateY(-90deg) translateZ(22px); }
.fl-cube.c-sm .fl-face.f-top { transform: rotateX(90deg) translateZ(22px); }
.fl-cube.c-sm .fl-face.f-bottom { transform: rotateX(-90deg) translateZ(22px); }
@keyframes flCubeSpin {
    0% { transform: rotateX(18deg) rotateY(0deg) rotateZ(8deg); }
    50% { transform: translateY(-12px) rotateX(198deg) rotateY(180deg) rotateZ(8deg); }
    100% { transform: rotateX(378deg) rotateY(360deg) rotateZ(8deg); }
}
@keyframes flCubeSpinAlt {
    0% { transform: rotateX(-20deg) rotateY(360deg) rotateZ(12deg); }
    50% { transform: translateY(-10px) rotateX(160deg) rotateY(180deg) rotateZ(12deg); }
    100% { transform: rotateX(340deg) rotateY(0deg) rotateZ(12deg); }
}

.fl-dot-trails {
    position: absolute;
    inset: 0;
    overflow: hidden;
    z-index: 6;
}
.fl-trail {
    position: absolute;
    top: -140px;
    width: 6px;
    height: 150px;
    background-repeat: repeat-y;
    background-size: 6px 16px;
    -webkit-mask-image: linear-gradient(to bottom, transparent 0%, #000 35%, #000 85%, transparent 100%);
    mask-image: linear-gradient(to bottom, transparent 0%, #000 35%, #000 85%, transparent 100%);
    animation: flRainFall linear infinite;
    opacity: 0.6;
}
.fl-trail.cyan {
    background-image: radial-gradient(circle, #00e5ff 2px, transparent 2.4px);
    filter: drop-shadow(0 0 6px #00e5ff);
}
.fl-trail.emerald {
    background-image: radial-gradient(circle, #34d399 2px, transparent 2.4px);
    filter: drop-shadow(0 0 6px #10b981);
}
.fl-trail.pink {
    background-image: radial-gradient(circle, #e879f9 2px, transparent 2.4px);
    filter: drop-shadow(0 0 6px #c026d3);
}
@keyframes flRainFall {
    0% { transform: translateY(-20vh); opacity: 0; }
    15% { opacity: 0.68; }
    85% { opacity: 0.62; }
    100% { transform: translateY(118vh); opacity: 0; }
}

.fl-particle {
    position: absolute;
    bottom: -10px;
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: #00e5ff;
    box-shadow: 0 0 10px #00e5ff;
    animation: flParticleRise linear infinite;
    opacity: 0;
    z-index: 6;
}
.fl-particle.p-emerald {
    background: #34d399;
    box-shadow: 0 0 10px #10b981;
}
.fl-particle.p-pink {
    background: #e879f9;
    box-shadow: 0 0 10px #c026d3;
}
@keyframes flParticleRise {
    0% { transform: translateY(0) scale(0.7); opacity: 0; }
    20% { opacity: 0.85; }
    80% { opacity: 0.65; }
    100% { transform: translateY(-90vh) scale(1.2); opacity: 0; }
}

.fl-hud-corner {
    position: absolute;
    width: 24px;
    height: 24px;
    border-color: rgba(0, 229, 255, 0.48);
    border-style: solid;
    z-index: 7;
    pointer-events: none;
}
.fl-hud-corner.tl { top: 10px; left: 10px; border-width: 2px 0 0 2px; }
.fl-hud-corner.tr { top: 10px; right: 10px; border-width: 2px 2px 0 0; border-color: rgba(192, 38, 211, 0.48); }
.fl-hud-corner.bl { bottom: 10px; left: 10px; border-width: 0 0 2px 2px; border-color: rgba(52, 211, 153, 0.48); }
.fl-hud-corner.br { bottom: 10px; right: 10px; border-width: 0 2px 2px 0; }

.fl-scanlines {
    position: absolute;
    inset: 0;
    z-index: 7;
    background: repeating-linear-gradient(180deg, rgba(255,255,255,0.022) 0px, rgba(255,255,255,0.022) 1px, transparent 1px, transparent 4px);
    opacity: 0.42;
}

html body [data-testid="stSidebar"] {
z-index: 999 !important;
    background: linear-gradient(180deg, rgba(6, 12, 34, 0.84) 0%, rgba(11, 16, 48, 0.88) 55%, rgba(5, 10, 28, 0.92) 100%) !important;
    backdrop-filter: blur(14px) !important;
    border-right: 1px solid rgba(0, 229, 255, 0.32) !important;
    box-shadow: 6px 0 28px rgba(0, 0, 0, 0.45), 1px 0 14px rgba(0, 229, 255, 0.14) !important;
}
html body [data-testid="stSidebar"] > div:first-child {
    background: transparent !important;
}

html body [data-testid="stVerticalBlockBorderWrapper"],
html body [data-testid="stForm"],
html body [data-testid="stMetric"] {
    background: rgba(8, 16, 42, __CARD_ALPHA__) !important;
    backdrop-filter: blur(12px) !important;
    border: 1px solid rgba(56, 189, 248, 0.32) !important;
    border-radius: 16px !important;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.08) !important;
    transition: border-color 0.22s ease, box-shadow 0.22s ease !important;
}
html body [data-testid="stVerticalBlockBorderWrapper"]:hover,
html body [data-testid="stForm"]:hover,
html body [data-testid="stMetric"]:hover {
    border-color: rgba(0, 229, 255, 0.62) !important;
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.50), 0 0 20px rgba(0, 229, 255, 0.18) !important;
}

html body [data-testid="stExpander"] {
    background: rgba(8, 15, 38, 0.66) !important;
    backdrop-filter: blur(10px) !important;
    border: 1px solid rgba(56, 189, 248, 0.26) !important;
    border-radius: 12px !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}
html body [data-testid="stExpander"]:hover {
    border-color: rgba(0, 229, 255, 0.54) !important;
    box-shadow: 0 0 14px rgba(0, 229, 255, 0.16) !important;
}

html body .stButton > button,
html body [data-testid="stFormSubmitButton"] > button {
    transition: transform 0.16s ease, box-shadow 0.2s ease, border-color 0.2s ease !important;
}
html body .stButton > button:hover,
html body [data-testid="stFormSubmitButton"] > button:hover {
    transform: translateY(-1px) !important;
    border-color: #00e5ff !important;
    box-shadow: 0 0 18px rgba(0, 229, 255, 0.35), 0 6px 16px rgba(0, 0, 0, 0.35) !important;
}

@media (prefers-reduced-motion: reduce) {
    .fl-scene * {
        animation: none !important;
    }
}

@media (max-width: 900px) {
    .fl-cube-wrap {
        display: none;
    }
}
"""

FINLIFE_3D_SCENE_HTML = """
<div class="fl-scene" aria-hidden="true">
    <div class="fl-fx-layer">
        <div class="fl-orb fl-orb-cyan"></div>
        <div class="fl-orb fl-orb-pink"></div>
        <div class="fl-orb fl-orb-emerald"></div>
        <div class="fl-orb fl-orb-floor"></div>
        <div class="fl-sun-wrap"><div class="fl-sun"></div></div>
        <div class="fl-horizon-flare"></div>
        <div class="fl-shooting-star s1"></div>
        <div class="fl-shooting-star s2"></div>
        <svg class="fl-skyline" viewBox="0 0 1440 205" preserveAspectRatio="xMidYMax slice" xmlns="http://www.w3.org/2000/svg">
            <g fill="#080e28" stroke="#38bdf8" stroke-opacity="0.34" stroke-width="1.2">
                <rect x="0" y="96" width="58" height="109"/><rect x="52" y="54" width="44" height="151"/><rect x="92" y="112" width="52" height="93"/>
                <rect x="138" y="34" width="60" height="171"/><polygon points="168,6 172,34 164,34" fill="#00e5ff" stroke="none"/>
                <rect x="194" y="88" width="48" height="117"/><rect x="238" y="122" width="68" height="83"/><rect x="302" y="78" width="50" height="127"/>
                <rect x="348" y="138" width="90" height="67"/><rect x="434" y="118" width="56" height="87"/><rect x="486" y="148" width="84" height="57"/>
                <rect x="880" y="142" width="76" height="63"/><rect x="952" y="108" width="54" height="97"/><rect x="1002" y="132" width="66" height="73"/>
                <rect x="1064" y="74" width="52" height="131"/><rect x="1112" y="114" width="58" height="91"/>
                <rect x="1166" y="30" width="64" height="175"/><polygon points="1198,2 1202,30 1194,30" fill="#c026d3" stroke="none"/>
                <rect x="1226" y="90" width="56" height="115"/><rect x="1278" y="58" width="46" height="147"/><rect x="1320" y="110" width="58" height="95"/><rect x="1374" y="72" width="66" height="133"/>
            </g>
            <g fill="#00e5ff" opacity="0.62">
                <rect x="64" y="68" width="4" height="8"/><rect x="76" y="68" width="4" height="8"/><rect x="64" y="86" width="4" height="8"/><rect x="76" y="104" width="4" height="8"/>
                <rect x="150" y="50" width="5" height="6"/><rect x="166" y="50" width="5" height="6"/><rect x="180" y="66" width="5" height="6"/><rect x="150" y="86" width="5" height="6"/><rect x="166" y="104" width="5" height="6"/>
                <rect x="1078" y="90" width="4" height="8"/><rect x="1092" y="90" width="4" height="8"/><rect x="1078" y="112" width="4" height="8"/>
                <rect x="1182" y="48" width="5" height="7"/><rect x="1198" y="48" width="5" height="7"/><rect x="1212" y="68" width="5" height="7"/><rect x="1182" y="88" width="5" height="7"/><rect x="1290" y="76" width="4" height="8"/><rect x="1302" y="96" width="4" height="8"/>
            </g>
            <g fill="#34d399" opacity="0.58">
                <rect x="16" y="112" width="5" height="6"/><rect x="32" y="128" width="5" height="6"/><rect x="180" y="122" width="5" height="6"/><rect x="316" y="94" width="4" height="7"/>
                <rect x="1126" y="130" width="4" height="7"/><rect x="1240" y="108" width="5" height="6"/><rect x="1394" y="92" width="5" height="7"/>
            </g>
            <g fill="#e879f9" opacity="0.52">
                <rect x="104" y="128" width="4" height="7"/><rect x="206" y="104" width="4" height="7"/><rect x="966" y="126" width="4" height="6"/><rect x="1198" y="112" width="5" height="7"/><rect x="1336" y="128" width="5" height="6"/>
            </g>
        </svg>
        <svg class="fl-mountains" viewBox="0 0 1440 112" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
            <defs>
                <linearGradient id="flMtnFill" x1="0%" y1="0%" x2="0%" y2="100%">
                    <stop offset="0%" stop-color="#17194f" stop-opacity="0.90"/>
                    <stop offset="100%" stop-color="#060922" stop-opacity="0.98"/>
                </linearGradient>
            </defs>
            <polygon points="0,112 0,70 72,34 148,76 236,14 328,68 414,44 520,98 610,112" fill="url(#flMtnFill)" stroke="#00e5ff" stroke-width="1.5" stroke-opacity="0.65"/>
            <polyline points="72,34 96,112 236,14 254,112 328,68 414,44 428,112" fill="none" stroke="#c026d3" stroke-width="1" stroke-opacity="0.4"/>
            <polygon points="830,112 924,92 1018,42 1110,72 1208,12 1296,64 1372,30 1440,64 1440,112" fill="url(#flMtnFill)" stroke="#c026d3" stroke-width="1.5" stroke-opacity="0.62"/>
            <polyline points="1018,42 1044,112 1208,12 1188,112 1296,64 1372,30 1358,112" fill="none" stroke="#00e5ff" stroke-width="1" stroke-opacity="0.4"/>
        </svg>
        <div class="fl-grid-wrap">
            <div class="fl-grid-plane"></div>
            <div class="fl-sun-reflect"></div>
            <svg class="fl-highway-svg" viewBox="0 0 1440 260" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <linearGradient id="flLaneGrad" x1="0%" y1="0%" x2="0%" y2="100%">
                        <stop offset="0%" stop-color="#c026d3" stop-opacity="0.06"/>
                        <stop offset="42%" stop-color="#38bdf8" stop-opacity="0.5"/>
                        <stop offset="100%" stop-color="#00e5ff" stop-opacity="0.88"/>
                    </linearGradient>
                    <linearGradient id="flCenterRoad" x1="0%" y1="0%" x2="0%" y2="100%">
                        <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.22"/>
                        <stop offset="100%" stop-color="#05081e" stop-opacity="0.0"/>
                    </linearGradient>
                </defs>
                <polygon points="690,0 750,0 1120,260 320,260" fill="url(#flCenterRoad)"/>
                <line x1="690" y1="0" x2="310" y2="260" stroke="url(#flLaneGrad)" stroke-width="2.8"/>
                <line x1="750" y1="0" x2="1130" y2="260" stroke="url(#flLaneGrad)" stroke-width="2.8"/>
                <line x1="710" y1="0" x2="540" y2="260" stroke="#00e5ff" stroke-width="1.5" stroke-opacity="0.6" class="fl-rail-pulse"/>
                <line x1="730" y1="0" x2="900" y2="260" stroke="#e879f9" stroke-width="1.5" stroke-opacity="0.6" class="fl-rail-pulse"/>
                <line x1="720" y1="0" x2="720" y2="260" stroke="#34d399" stroke-width="1.8" stroke-opacity="0.5" class="fl-rail-pulse"/>
                <line x1="660" y1="0" x2="20" y2="260" stroke="#00e5ff" stroke-width="1.1" stroke-opacity="0.32"/>
                <line x1="780" y1="0" x2="1420" y2="260" stroke="#00e5ff" stroke-width="1.1" stroke-opacity="0.32"/>
            </svg>
            <div class="fl-grid-vignette"></div>
        </div>
        <div class="fl-horizon-glow"></div>
        <div class="fl-radar-wave"></div>
        <div class="fl-cube-wrap c-right">
            <div class="fl-cube">
                <div class="fl-face f-front"></div><div class="fl-face f-back"></div>
                <div class="fl-face f-right"></div><div class="fl-face f-left"></div>
                <div class="fl-face f-top"></div><div class="fl-face f-bottom"></div>
            </div>
        </div>
        <div class="fl-cube-wrap c-left">
            <div class="fl-cube c-sm">
                <div class="fl-face f-front"></div><div class="fl-face f-back"></div>
                <div class="fl-face f-right"></div><div class="fl-face f-left"></div>
                <div class="fl-face f-top"></div><div class="fl-face f-bottom"></div>
            </div>
        </div>
        <div class="fl-dot-trails">
            <div class="fl-trail cyan" style="left:3%; animation-duration:6.2s; animation-delay:0s;"></div>
            <div class="fl-trail emerald" style="left:12%; animation-duration:7.6s; animation-delay:1.8s;"></div>
            <div class="fl-trail pink" style="left:24%; animation-duration:6.8s; animation-delay:3.2s;"></div>
            <div class="fl-trail cyan" style="left:41%; animation-duration:8.4s; animation-delay:0.6s;"></div>
            <div class="fl-trail pink" style="left:58%; animation-duration:7.2s; animation-delay:2.4s;"></div>
            <div class="fl-trail emerald" style="left:79%; animation-duration:6.6s; animation-delay:1.2s;"></div>
            <div class="fl-trail cyan" style="left:90%; animation-duration:5.9s; animation-delay:2.9s;"></div>
            <div class="fl-trail pink" style="left:96%; animation-duration:7.8s; animation-delay:0.4s;"></div>
        </div>
        <div class="fl-particle" style="left:7%; animation-duration:8s; animation-delay:0s;"></div>
        <div class="fl-particle p-emerald" style="left:21%; animation-duration:10s; animation-delay:1.8s;"></div>
        <div class="fl-particle p-pink" style="left:36%; animation-duration:9s; animation-delay:3.1s;"></div>
        <div class="fl-particle" style="left:52%; animation-duration:11s; animation-delay:0.9s;"></div>
        <div class="fl-particle p-emerald" style="left:68%; animation-duration:8.8s; animation-delay:2.5s;"></div>
        <div class="fl-particle p-pink" style="left:84%; animation-duration:9.5s; animation-delay:4s;"></div>
        <div class="fl-particle" style="left:94%; animation-duration:8.2s; animation-delay:1.4s;"></div>
        <div class="fl-hud-corner tl"></div>
        <div class="fl-hud-corner tr"></div>
        <div class="fl-hud-corner bl"></div>
        <div class="fl-hud-corner br"></div>
        <div class="fl-scanlines"></div>
    </div>
</div>
"""


def _compact(raw_text: str) -> str:
    """Thu gọn HTML/CSS thành 1 dòng liền mạch để Streamlit luôn nạp chuẩn."""
    return re.sub(r"\s+", " ", raw_text).strip()


def inject_finlife_3d_bg(mode: str = "vivid") -> None:
    glow = "0.32" if mode == "subtle" else "0.52"
    dot_alpha = "0.14" if mode == "subtle" else "0.22"
    raw_css = """
    html body div.stApp,
    html body div[data-testid="stAppViewContainer"],
    html body [data-testid="stAppViewContainer"] {
        background-color: #071b22 !important;
        background-image:
            radial-gradient(circle at 12% 18%, rgba(16, 185, 129, __GLOW__) 0%, transparent 45%),
            radial-gradient(circle at 88% 12%, rgba(20, 184, 166, __GLOW__) 0%, transparent 45%),
            radial-gradient(circle at 75% 88%, rgba(245, 158, 11, 0.24) 0%, transparent 48%),
            radial-gradient(rgba(167, 243, 208, __DOT__) 1.2px, transparent 1.2px) !important;
        background-size: 100% 100%, 100% 100%, 100% 100%, 26px 26px !important;
        background-repeat: no-repeat, no-repeat, no-repeat, repeat !important;
        background-attachment: fixed !important;
    }
    html body [data-testid="stAppViewContainer"] > .main,
    html body [data-testid="stMain"],
    html body [data-testid="stMainBlockContainer"],
    html body [data-testid="stAppViewBlockContainer"],
    html body section.main,
    html body .block-container {
        background: transparent !important;
    }
    html body [data-testid="stSidebar"] {
        z-index: 999 !important;
        background: rgba(6, 22, 26, 0.88) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        border-right: 1px solid rgba(52, 211, 153, 0.28) !important;
    }
    html body [data-testid="stSidebar"] > div:first-child {
        background: transparent !important;
    }
    html body [data-testid="stHeader"] {
        z-index: 998 !important;
        background: transparent !important;
    }
    """
    css = (
        raw_css.replace("__GLOW__", glow)
        .replace("__DOT__", dot_alpha)
    )
    css = " ".join(css.split())
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
