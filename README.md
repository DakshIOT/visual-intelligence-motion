<div align="center">

# 👁️ Visual Intelligence Motion

### One step closer to seeing video like a human

![Research](https://img.shields.io/badge/research-living-blue) ![Motion](https://img.shields.io/badge/motion-physics-purple) ![Vision](https://img.shields.io/badge/vision-intelligence-green)

**AI samples frames. Humans construct motion.**

</div>

## 🧠 Why
Minor discrepancies break feel. Visualization first, code second.
Humans: apparent motion · filling-in · prediction · optic flow · motion energy

## 🔬 Pipeline
**Video → Frames → Zoom crops → Edges → Motion heat → Flow → Residual → Anchor → Spring → Diff → Feel test**

## 📊 Data we measure
| Signal | Tool | Tells us |
|---|---|---|
| Frames | ffmpeg native fps | timing, phases |
| Heat | frame diff | where motion lives |
| Flow | optical flow | direction + speed |
| Events | pixel change | edges in motion |
| Residual | prediction error | surprise / jitter |
| Spring | stiffness/damping fit | feel |

## 📚 Research
| Scientist / Book | Idea |
|---|---|
| Hoffman — *Visual Intelligence* | vision constructs |
| Gibson — *Ecological Approach* | optic flow invariants |
| Helmholtz | unconscious inference |
| Marr — *Vision* | primal sketch |
| Adelson & Bergen | motion energy x-y-t |
| Rao & Ballard | predictive coding |
| Friston | free energy / surprise |
| Flow4Agent | optical-flow prior |

Repos/methods: animation-video-to-code · motiscope · reverse-engineer-animation · event-based vision

## 🎯 Experiments
- Calendar Popover Motion — notch lobe, rummy-card icons, spring 235/25
- Calendar Roll Motion — paper cylinder, odometer, ~0.7s roll

## 🔁 Living repo
Every talk, research, mistake and motion updates README + [LESSONS.md](LESSONS.md). What we used, what failed, what corrected.

<div align="center"><b>Visualization is important.</b></div>

## One Flow
Video -> dense frames -> RIFE slow-mo -> RAFT/SEA-RAFT flow heat -> Flow4Agent motion tokens -> edges/primal sketch -> prediction residual -> invariant anchor -> spring fit -> build single-element -> screenshot diff -> Daksh feel -> lessons/repo/skill update -> repeat

Architecture: [ARCHITECTURE.md](ARCHITECTURE.md) perception, representation, physics, generation, verification, learning.
