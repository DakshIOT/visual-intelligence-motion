# Dataset
| Motion | Source | Spring/Timing | Key Tech / Notes | Feel |
|---|---|---|---|---|
| Calendar Popover | video 6s 60fps (`1080×1080`) | `235/25` ($\zeta=0.815$), ~2px overshoot (`0.33-0.82%`), jerk `-2.782`, delayed content fade `p:0.54->0.92` | concave U-lobe notch (`83/53px`), 12 rings on top, today-23 handoff, `Inter` v2 polish | **`9/10` (v2 promoted; v1 was 7/10)** |
| Calendar Roll | video 5s 60fps | `~0.7s` roll, then odometer `0.4s` | paper cylinder lip, single-step odometer, camera zoom separated | pending |
| Referral Bonus Split | video 5s 60fps | `k=55, c=13` ($\zeta=0.876$), flip `1.0–1.2s`, fan `1.5–1.7s`, portrait `1.8s` | photographic assets, medallion crossfade, fold + glare + lift shadow | pending |
| Energy Cards (particle grass) | video 16.8s 60fps (`motion-test4`, 84 @5fps) | stagger `0.55s`/card, night `6.8–8.6s`, charge `9.4–12.6s`, truck `13.3–14.7s`, loop `16.8s` | v1 canvas particles + generated assets | pending |
| Energy Cards v2 pixel redo | same video, 16 timestamps + zoom crops | GSAP `16.8s` loop, Three.js `2600` pts/card, `k=0.042 d=0.845`, pointer `R=0.34W` | bladeless turbines, truckless depot, 3-stop day→dusk→night | pending |
| Tilt Rotor Grass | referenced in `AGENT_HANDOFF.md` | pending measurement | awaiting frame extraction & `LESSONS.md` entry | pending |
| VELUM 2026 Weather Card | 10.3s 57fps (1542x1266) | 43x54 grid (20px FFT), ~28fps stepped, halflife 0.08s cursor spring, 13.5Hz random inner churn | 3-frame heat traced exact cursor loop + 3 static exclusion zones. 3x zoom crop r | **`9.0/10`** |
