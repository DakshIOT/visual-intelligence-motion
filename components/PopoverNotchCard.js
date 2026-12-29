/**
 * PopoverNotchCard — Proven 9/10 single-element popover + concave liquid notch geometry.
 *
 * Extracted from the verified Calendar Popover v2 build (`9/10` feel score, Daksh 2026-12-30).
 * Solves:
 *   - `notch` & `desync` bugs across 320–600px (single closed SVG path, recomputed from live rects)
 *   - Delayed inner content fade (`phaseProgress(p, 0.54, 0.92)`, measured from real 60fps video)
 *   - CSS stacking-context trap reminder (render active anchor circle as a sibling ABOVE popover!)
 */

import { clamp, phaseProgress } from "./spring.js";

/**
 * Compute exact single-element popover + smooth concave U-lobe SVG path and anchor coords.
 * All rect inputs are in the shared container's pixel coordinate space.
 */
export function computePopoverNotchGeometry({
  containerWidth,
  calLeft,
  calTop,
  calWidth,
  calHeight,
  anchorCx,
  anchorCy,
  anchorHeight,
  widthRatio = 0.92,
  circleRadiusRatio = 0.44,
  haloRatio = 1.44,
  filletRatio = 0.56,
  topInsetRatio = 0.022,
  maxRadius = 30,
}) {
  const popW = calWidth * widthRatio;
  const popLeft = (containerWidth - popW) * 0.5;
  const circleR = anchorHeight * circleRadiusRatio;
  const lobeR = circleR * haloRatio;
  const notchBottom = anchorCy + lobeR;
  const bodyBottom = anchorCy - circleR * 1.04;
  const popTop = calTop + calHeight * topInsetRatio;
  const bodyH = Math.max(100, bodyBottom - popTop);
  const totalH = notchBottom - popTop;
  const br = Math.min(maxRadius, popW * 0.082);

  const nx = clamp(anchorCx - popLeft, br + lobeR * 1.5, popW - br - lobeR * 1.5);
  const f = lobeR * filletRatio;
  const yLobeCenter = anchorCy - popTop;

  const pathD = [
    `M ${br} 0`,
    `H ${popW - br}`,
    `Q ${popW} 0 ${popW} ${br}`,
    `V ${bodyH - br}`,
    `Q ${popW} ${bodyH} ${popW - br} ${bodyH}`,
    `H ${nx + lobeR + f}`,
    `C ${nx + lobeR + f * 0.25} ${bodyH}, ${nx + lobeR} ${bodyH + f * 0.2}, ${nx + lobeR} ${yLobeCenter}`,
    `A ${lobeR} ${lobeR} 0 0 1 ${nx - lobeR} ${yLobeCenter}`,
    `C ${nx - lobeR} ${bodyH + f * 0.2}, ${nx - lobeR - f * 0.25} ${bodyH}, ${nx - lobeR - f} ${bodyH}`,
    `H ${br}`,
    `Q 0 ${bodyH} 0 ${bodyH - br}`,
    `V ${br}`,
    `Q 0 0 ${br} 0`,
    `Z`,
  ].join(" ");

  return {
    left: popLeft,
    top: popTop,
    width: popW,
    bodyHeight: bodyH,
    totalHeight: totalH,
    originX: nx,
    originY: bodyH + lobeR * 0.5,
    circleCenter: { x: anchorCx, y: anchorCy, radius: circleR },
    pathD,
  };
}

/**
 * Compute synchronized visual state for a single live spring progress `p`.
 * Drives scrim, popover scale/rise, delayed inner content reveal, anchor circle swap & ripple.
 */
export function computePopoverFrameState(p, { maxScrimOpacity = 0.132 } = {}) {
  const pc = clamp(p, 0, 1.08); // allow real subtle overshoot (~0.5–1.5%)
  const pClamped = clamp(p, 0, 1);
  const contentAlpha = phaseProgress(p, 0.54, 0.92);
  const swap = phaseProgress(p, 0.0, 0.30);
  const rippleProgress = phaseProgress(p, 0.0, 0.36);

  return {
    scrimOpacity: maxScrimOpacity * pClamped,
    popoverTransform: `translate3d(0, ${((1 - pc) * 18).toFixed(2)}px, 0) scale(${(0.26 + 0.74 * pc).toFixed(4)}, ${(0.18 + 0.82 * pc).toFixed(4)})`,
    popoverOpacity: clamp(phaseProgress(p, 0.02, 0.22), 0, 1),
    contentOpacity: contentAlpha,
    contentOffsetY: (1 - contentAlpha) * 6,
    anchorClosedOpacity: 1 - swap,
    anchorActiveOpacity: swap,
    anchorActiveScale: 0.76 + 0.24 * clamp(p, 0, 1.05),
    rippleOpacity: Math.sin(rippleProgress * Math.PI) * 0.85,
    rippleScale: 0.7 + rippleProgress * 0.48,
    looksOpen: p > 0.5,
  };
}
