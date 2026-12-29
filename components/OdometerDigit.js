/**
 * OdometerDigit — Single-step vertical digit roll with edge fade mask.
 *
 * Implements the Calendar Roll re-audit rule:
 *   - Keep `$`, `,`, and `.` STATIC.
 *   - Transition each changed digit in ONE step (new digit enters from below/above),
 *     never spinning through 9 -> 0 -> 1 -> 2.
 */

export function createOdometerDigitStyles() {
  return `
.vim-odo {
  display: inline-flex;
  align-items: baseline;
  font-variant-numeric: tabular-nums;
  line-height: 1;
}
.vim-odo-slot {
  position: relative;
  display: inline-block;
  overflow: hidden;
  height: 1.05em;
  width: 0.62em;
  -webkit-mask-image: linear-gradient(to bottom, transparent 0%, #000 16%, #000 84%, transparent 100%);
  mask-image: linear-gradient(to bottom, transparent 0%, #000 16%, #000 84%, transparent 100%);
}
.vim-odo-track {
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  display: flex;
  flex-direction: column;
  will-change: transform;
}
.vim-odo-char {
  display: inline-block;
  height: 1.05em;
  line-height: 1.05em;
  text-align: center;
}
`;
}

/**
 * Pure helper computing transform progress for a single-step digit transition.
 * `direction`: +1 (new digit enters from below), -1 (enters from above).
 */
export function odometerTransforms(progress, direction = 1) {
  const p = Math.max(0, Math.min(1, progress));
  const oldY = -direction * p * 100;
  const newY = direction * (1 - p) * 100;
  const blurPx = Math.sin(p * Math.PI) * 1.4;
  return {
    oldTransform: `translate3d(0, ${oldY.toFixed(2)}%, 0)`,
    newTransform: `translate3d(0, ${newY.toFixed(2)}%, 0)`,
    blur: `blur(${blurPx.toFixed(2)}px)`,
  };
}
