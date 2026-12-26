# Reading notes and scope

* [Jouppi et al., In-Datacenter Performance Analysis of a Tensor Processing Unit](https://arxiv.org/abs/1704.04760). Large integer matrix engine and the importance of bandwidth. No TPU timing is imported.
* [Samajdar et al., SCALE-Sim](https://arxiv.org/abs/1811.02883) and the [open-source simulator](https://github.com/scalesim-project/SCALE-Sim). Motivates aspect ratio and bandwidth controls. The model here is derived for one registered output-stationary engine, independently of the simulator.
* [Yüzügüler et al., Scale-out Systolic Arrays](https://arxiv.org/abs/2203.11540). Pod granularity, tiling and interconnect. Our two halves cannot execute independent jobs.
* [Lym and Erez, FlexSA](https://arxiv.org/abs/2004.13027) and [Han et al., ReDas](https://arxiv.org/abs/2302.07520). Flexible arrays and mapping are prior art. We retain one dataflow.
* [Altamura et al., SISA](https://arxiv.org/abs/2603.29913). Closest conceptual precedent, with horizontal slabs and independent scheduling. Here one finite-state machine keeps both slabs in lockstep and recycles four input lanes for weights.
* [Hardware Accelerator for Multi-Head Attention and Position-Wise Feed-Forward in the Transformer](https://arxiv.org/abs/2009.08605) and [Vaswani et al., Attention Is All You Need](https://arxiv.org/abs/1706.03762). Motivation for separating attention from projections and feed-forward layers. This study isolates dense products.

These are sources for context. No published performance numbers serve as baselines.
