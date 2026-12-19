import re
import streamlit as st

FINLIFE_3D_CSS = """
html, body, html body div.stApp {
    background-color: #041217 !important;
}

html body [data-testid="stMain"],
html body section.main {
    position: relative !important;
    z-index: 1 !important;
    background: transparent !important;
}

html body [data-testid="stMainBlockContainer"],
html body [data-testid="stAppViewBlockContainer"],
html body .block-container {
    background: transparent !important;
}

html body [data-testid="stElementContainer"]:has(.fl-bg-stage),
html body .element-container:has(.fl-bg-stage) {
    height: 0 !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: visible !important;
}

html body [data-testid="stSidebar"] {
    z-index: 999 !important;
    background: linear-gradient(180deg, rgba(4, 19, 24, 0.82) 0%, rgba(5, 24, 29, 0.87) 55%, rgba(3, 14, 19, 0.92) 100%) !important;
    backdrop-filter: blur(14px) !important;
    -webkit-backdrop-filter: blur(14px) !important;
    border-right: 1px solid rgba(52, 211, 153, 0.28) !important;
    box-shadow: 6px 0 28px rgba(0, 0, 0, 0.42) !important;
}

html body [data-testid="stSidebar"] > div:first-child {
    background: transparent !important;
}

html body [data-testid="stHeader"] {
    z-index: 998 !important;
    background: transparent !important;
}

html body [data-testid="stVerticalBlockBorderWrapper"],
html body [data-testid="stForm"],
html body [data-testid="stMetric"] {
    background: rgba(5, 22, 28, __CARD_ALPHA__) !important;
    backdrop-filter: blur(12px) !important;
    -webkit-backdrop-filter: blur(12px) !important;
    border: 1px solid rgba(52, 211, 153, 0.26) !important;
    border-radius: 16px !important;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.40), inset 0 1px 0 rgba(255, 255, 255, 0.07) !important;
    transition: border-color 0.22s ease, box-shadow 0.22s ease !important;
}

html body [data-testid="stVerticalBlockBorderWrapper"]:hover,
html body [data-testid="stForm"]:hover,
html body [data-testid="stMetric"]:hover {
    border-color: rgba(52, 211, 153, 0.56) !important;
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.48), 0 0 22px rgba(16, 185, 129, 0.16) !important;
}

html body [data-testid="stExpander"] {
    background: rgba(6, 22, 28, 0.68) !important;
    border: 1px solid rgba(52, 211, 153, 0.22) !important;
    border-radius: 12px !important;
}

.fl-bg-stage {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    overflow: hidden;
    pointer-events: none;
    z-index: -1;
    opacity: __FX_OPACITY__;
    background:
        radial-gradient(ellipse at 20% 15%, #0a3538 0%, transparent 55%),
        radial-gradient(ellipse at 85% 25%, #0b2d38 0%, transparent 50%),
        radial-gradient(ellipse at 50% 100%, #062522 0%, transparent 60%),
        linear-gradient(160deg, #031015 0%, #04191f 52%, #020c10 100%);
}

.fl-aurora {
    position: absolute;
    border-radius: 50%;
    filter: blur(78px);
    will-change: transform;
}

.fl-aurora-a {
    width: 62vw;
    height: 46vh;
    top: -12vh;
    left: -10vw;
    background: radial-gradient(circle, rgba(16, 185, 129, 0.42) 0%, rgba(20, 184, 166, 0.16) 48%, transparent 74%);
    animation: fl-drift-a 16s ease-in-out infinite alternate;
}

.fl-aurora-b {
    width: 58vw;
    height: 50vh;
    bottom: -14vh;
    right: -12vw;
    background: radial-gradient(circle, rgba(245, 158, 11, 0.24) 0%, rgba(16, 185, 129, 0.26) 44%, transparent 72%);
    animation: fl-drift-b 20s ease-in-out infinite alternate;
}

.fl-floor-wrap {
    position: absolute;
    left: -20%;
    right: -20%;
    bottom: -8%;
    height: 58%;
    perspective: 760px;
    overflow: hidden;
    -webkit-mask-image: linear-gradient(to bottom, transparent 0%, rgba(0, 0, 0, 0.90) 36%, rgba(0, 0, 0, 0.72) 100%);
    mask-image: linear-gradient(to bottom, transparent 0%, rgba(0, 0, 0, 0.90) 36%, rgba(0, 0, 0, 0.72) 100%);
}

.fl-floor {
    position: absolute;
    left: -12%;
    right: -12%;
    top: -44px;
    bottom: -40%;
    transform-origin: 50% 100%;
    background-image:
        radial-gradient(rgba(110, 231, 183, 0.62) 1.5px, transparent 1.7px),
        linear-gradient(to right, rgba(20, 184, 166, 0.16) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(20, 184, 166, 0.16) 1px, transparent 1px);
    background-size: 44px 44px;
    animation: fl-floor-glide 5.5s linear infinite;
    will-change: transform;
}

.fl-orbit-rig {
    position: absolute;
    top: 28%;
    right: 8%;
    width: 440px;
    height: 440px;
    perspective: 1100px;
    transform-style: preserve-3d;
}

.fl-core-orb {
    position: absolute;
    top: 50%;
    left: 50%;
    width: 122px;
    height: 122px;
    margin: -61px 0 0 -61px;
    border-radius: 50%;
    background:
        radial-gradient(circle at 30% 28%, rgba(236, 253, 245, 0.85) 0%, rgba(52, 211, 153, 0.48) 26%, rgba(13, 148, 136, 0.30) 58%, rgba(4, 32, 34, 0.82) 100%);
    box-shadow:
        inset -14px -18px 28px rgba(2, 16, 20, 0.72),
        inset 10px 10px 22px rgba(255, 255, 255, 0.25),
        0 0 60px rgba(16, 185, 129, 0.34),
        0 0 110px rgba(20, 184, 166, 0.18);
    animation: fl-float-1 7s ease-in-out infinite;
}

.fl-ring {
    position: absolute;
    top: 50%;
    left: 50%;
    border-radius: 50%;
    transform-style: preserve-3d;
    will-change: transform;
}

.fl-ring-1 {
    width: 280px;
    height: 280px;
    margin: -140px 0 0 -140px;
    border: 1.5px solid rgba(52, 211, 153, 0.46);
    box-shadow: 0 0 18px rgba(52, 211, 153, 0.20);
    animation: fl-spin-1 14s linear infinite;
}

.fl-ring-2 {
    width: 356px;
    height: 356px;
    margin: -178px 0 0 -178px;
    border: 1.5px dashed rgba(251, 191, 36, 0.36);
    box-shadow: 0 0 18px rgba(245, 158, 11, 0.14);
    animation: fl-spin-2 22s linear infinite;
}

.fl-ring-3 {
    width: 428px;
    height: 428px;
    margin: -214px 0 0 -214px;
    border: 1px solid rgba(45, 212, 191, 0.28);
    animation: fl-spin-3 28s linear infinite;
}

.fl-node {
    position: absolute;
    top: -5px;
    left: 50%;
    width: 10px;
    height: 10px;
    margin-left: -5px;
    border-radius: 50%;
}

.fl-node-gold {
    background: #fde68a;
    box-shadow: 0 0 12px 4px rgba(251, 191, 36, 0.72);
}

.fl-node-mint {
    background: #a7f3d0;
    box-shadow: 0 0 12px 4px rgba(52, 211, 153, 0.74);
}

.fl-orb {
    position: absolute;
    border-radius: 50%;
    will-change: transform;
}

.fl-orb-1 {
    top: 14%;
    left: 16%;
    width: 84px;
    height: 84px;
    background: radial-gradient(circle at 32% 28%, rgba(255, 255, 255, 0.75) 0%, rgba(52, 211, 153, 0.34) 36%, rgba(6, 52, 54, 0.65) 100%);
    box-shadow: inset -8px -12px 20px rgba(2, 14, 18, 0.62), 0 0 36px rgba(16, 185, 129, 0.26);
    animation: fl-float-2 9s ease-in-out infinite;
}

.fl-orb-2 {
    bottom: 18%;
    left: 34%;
    width: 58px;
    height: 58px;
    background: radial-gradient(circle at 30% 28%, rgba(254, 243, 199, 0.85) 0%, rgba(245, 158, 11, 0.38) 38%, rgba(66, 38, 8, 0.62) 100%);
    box-shadow: inset -6px -10px 16px rgba(24, 14, 2, 0.62), 0 0 30px rgba(245, 158, 11, 0.28);
    animation: fl-float-3 11s ease-in-out infinite;
}

.fl-orb-3 {
    top: 62%;
    right: 32%;
    width: 44px;
    height: 44px;
    background: radial-gradient(circle at 30% 28%, rgba(204, 251, 241, 0.82) 0%, rgba(20, 184, 166, 0.38) 42%, rgba(4, 34, 36, 0.65) 100%);
    box-shadow: inset -5px -8px 14px rgba(2, 14, 18, 0.60), 0 0 24px rgba(20, 184, 166, 0.30);
    animation: fl-float-1 8s ease-in-out infinite reverse;
}

.fl-particles {
    position: absolute;
    inset: 0;
}

.fl-dot {
    position: absolute;
    bottom: -16px;
    border-radius: 50%;
    opacity: 0;
    animation: fl-rise linear infinite;
    will-change: transform, opacity;
}

.fl-vignette {
    position: absolute;
    inset: 0;
    background: radial-gradient(ellipse at 50% 45%, transparent 38%, rgba(2, 8, 12, 0.62) 100%);
}

@keyframes fl-drift-a {
    0% { transform: translate3d(0, 0, 0) scale(1); }
    100% { transform: translate3d(8vw, 6vh, 0) scale(1.14); }
}

@keyframes fl-drift-b {
    0% { transform: translate3d(0, 0, 0) scale(1.06); }
    100% { transform: translate3d(-9vw, -5vh, 0) scale(0.95); }
}

@keyframes fl-floor-glide {
    0% { transform: rotateX(70deg) translate3d(0, 0, 0); }
    100% { transform: rotateX(70deg) translate3d(0, 44px, 0); }
}

@keyframes fl-spin-1 {
    0% { transform: rotateX(72deg) rotateY(16deg) rotateZ(0deg); }
    100% { transform: rotateX(72deg) rotateY(16deg) rotateZ(360deg); }
}

@keyframes fl-spin-2 {
    0% { transform: rotateX(64deg) rotateY(-24deg) rotateZ(360deg); }
    100% { transform: rotateX(64deg) rotateY(-24deg) rotateZ(0deg); }
}

@keyframes fl-spin-3 {
    0% { transform: rotateX(78deg) rotateY(8deg) rotateZ(0deg); }
    100% { transform: rotateX(78deg) rotateY(8deg) rotateZ(360deg); }
}

@keyframes fl-float-1 {
    0%, 100% { transform: translate3d(0, 0, 0); }
    50% { transform: translate3d(0, -18px, 0); }
}

@keyframes fl-float-2 {
    0%, 100% { transform: translate3d(0, 0, 0); }
    50% { transform: translate3d(14px, -22px, 0); }
}

@keyframes fl-float-3 {
    0%, 100% { transform: translate3d(0, 0, 0); }
    50% { transform: translate3d(-12px, -16px, 0); }
}

@keyframes fl-rise {
    0% { transform: translate3d(0, 0, 0) scale(0.7); opacity: 0; }
    18% { opacity: 0.85; }
    80% { opacity: 0.55; }
    100% { transform: translate3d(18px, -112vh, 0) scale(1.15); opacity: 0; }
}

@media (max-width: 768px) {
    .fl-orbit-rig {
        right: -95px;
        top: 18%;
        transform: scale(0.66);
    }
}

@media (prefers-reduced-motion: reduce) {
    .fl-bg-stage * {
        animation: none !important;
    }
}
"""

FINLIFE_3D_SCENE_HTML = """
<div class="fl-bg-stage" aria-hidden="true">
    <div class="fl-aurora fl-aurora-a"></div>
    <div class="fl-aurora fl-aurora-b"></div>
    <div class="fl-floor-wrap"><div class="fl-floor"></div></div>
    <div class="fl-orbit-rig">
        <div class="fl-ring fl-ring-1"><span class="fl-node fl-node-gold"></span></div>
        <div class="fl-ring fl-ring-2"><span class="fl-node fl-node-mint"></span></div>
        <div class="fl-ring fl-ring-3"></div>
        <div class="fl-core-orb"></div>
    </div>
    <div class="fl-orb fl-orb-1"></div>
    <div class="fl-orb fl-orb-2"></div>
    <div class="fl-orb fl-orb-3"></div>
    <div class="fl-particles">
        <span class="fl-dot" style="left:8%;width:5px;height:5px;background:#6ee7b7;box-shadow:0 0 10px #34d399;animation-duration:13s;animation-delay:0s;"></span>
        <span class="fl-dot" style="left:19%;width:4px;height:4px;background:#fde68a;box-shadow:0 0 10px #fbbf24;animation-duration:17s;animation-delay:2s;"></span>
        <span class="fl-dot" style="left:31%;width:6px;height:6px;background:#99f6e4;box-shadow:0 0 12px #2dd4bf;animation-duration:15s;animation-delay:4s;"></span>
        <span class="fl-dot" style="left:44%;width:4px;height:4px;background:#6ee7b7;box-shadow:0 0 8px #10b981;animation-duration:19s;animation-delay:1s;"></span>
        <span class="fl-dot" style="left:56%;width:5px;height:5px;background:#fde68a;box-shadow:0 0 10px #f59e0b;animation-duration:14s;animation-delay:3s;"></span>
        <span class="fl-dot" style="left:67%;width:4px;height:4px;background:#a7f3d0;box-shadow:0 0 10px #34d399;animation-duration:16s;animation-delay:5s;"></span>
        <span class="fl-dot" style="left:78%;width:6px;height:6px;background:#5eead4;box-shadow:0 0 12px #14b8a6;animation-duration:18s;animation-delay:2.5s;"></span>
        <span class="fl-dot" style="left:89%;width:5px;height:5px;background:#fde68a;box-shadow:0 0 10px #fbbf24;animation-duration:12s;animation-delay:6s;"></span>
        <span class="fl-dot" style="left:25%;width:3px;height:3px;background:#d1fae5;box-shadow:0 0 8px #34d399;animation-duration:11s;animation-delay:7s;"></span>
        <span class="fl-dot" style="left:73%;width:3px;height:3px;background:#fef3c7;box-shadow:0 0 8px #fbbf24;animation-duration:13.5s;animation-delay:8s;"></span>
    </div>
    <div class="fl-vignette"></div>
</div>
"""


def _compact(raw_text: str) -> str:
    return re.sub(r"\s+", " ", raw_text).strip()


def inject_finlife_3d_bg(mode: str = "vivid") -> None:
    """
    Nạp nền 3D Emerald Aurora + Vòng quỹ đạo xoay cho FINLIFE.
    - mode="vivid": Rực rõ cho màn hình Đăng nhập & Trang chủ.
    - mode="subtle": Dịu hơn cho Trung tâm quản trị.
    """
    fx_opacity = "0.50" if mode == "subtle" else "0.96"
    card_alpha = "0.84" if mode == "subtle" else "0.70"

    css = re.sub(r"/\*.*?\*/", "", FINLIFE_3D_CSS, flags=re.S)
    css = css.replace("__FX_OPACITY__", fx_opacity).replace("__CARD_ALPHA__", card_alpha)
    css = _compact(css)
    scene = _compact(FINLIFE_3D_SCENE_HTML)
    st.markdown(f"<style>{css}</style>{scene}", unsafe_allow_html=True)
