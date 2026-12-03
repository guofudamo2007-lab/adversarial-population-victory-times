# 对抗性群体博弈的文献与研讨指南

**建议从 Mascle 的原题与 Zhu 的引理 2.1 对读。** 核心问题是，当同一字母发给所有棋子、所有不确定转移都由对手决定时，最优获胜时间怎样随棋子总数变化。读引理时先固定一次对手分配，再依次比较两个公共回答。这样可以看清概率量为何能用于确定性必胜结论。[Mascle 原始问题存档](https://github.com/michaelcadilhac/automata-exchange/blob/ffb9a16b747a0ecd6d8bc9e4aa8ec180a004f83f/24.16-speed-of-victory-in-adversarial-population-games.org) · [Zhu 修订版](https://doi.org/10.5281/zenodo.24725963)

## 结果应该引用哪一版

| 使用场景 | 应引资料 | 核对位置 |
|---|---|---|
| 叙述原猜想、原有的常数与多项式时间结论 | `Mascle2024` | Automata Exchange 24.16，2024 年 7 月 1 日。[原题](https://automata.exchange/24.16-speed-of-victory-in-adversarial-population-games/) |
| 记录两个否定答案及八字母 38 状态实例的首次公开版本 | `Zhu2026v10` | 2026 年 12 月 1 日，定理 1.1、1.2 和第 6 节。[版本 DOI](https://doi.org/10.5281/zenodo.24717421) |
| 引用两个主定理均可取固定二元字母表，或使用任意 \(N\) 的精确时间倍乘 | `Zhu2026v11` | 2026 年 12 月 2 日修订版，引理 4.1。三位编码将八字母实例的时间精确乘三。[版本 DOI](https://doi.org/10.5281/zenodo.24725963) |
| 指出所有规模可赢时的多项式获胜时间上界 | `BertrandEtAl2019` | 期刊版定理 2.6、第 5 节。会议版 `BertrandEtAl2017` 可一起引作模型来源。[LMCS](https://lmcs.episciences.org/5647) · [CONCUR](https://doi.org/10.4230/LIPIcs.CONCUR.2017.12) |

本包提供 12 条可复制的 BibTeX 记录，两条 Zhu 记录分别固定版本。DataCite 的题名、作者和版本号已核对。此包中的精确 \(N\log N\) 公式见配套笔记定理 F；引用该补充结论时，应指明来自本次伴读的推导。[BibTeX 文件](references.bib) · [数学笔记](horizon-note.md)

## 相邻文献各自做了什么

| 文献 | 与这篇论文的关系 |
|---|---|
| Nasu–Honda，1969；Gimbert–Oualhadj，2010 | 前者是概率自动机不可判定性的早期来源。后者给出简单概率自动机和 value-one 放大的直接背景。讨论严格切点归约时应写清阈值是严格的 \(>1/2\)。[Nasu–Honda](https://doi.org/10.1016/S0019-9958(69)90449-5) · [Gimbert–Oualhadj](https://doi.org/10.1007/978-3-642-14162-1_44) |
| Fijalkow，STACS 2016；TCS 2017 | 会议版、期刊版标题不同。完整预印本第 5.1 节、定理 7 的证明从简单 PFA 的严格切点出发，并展示重复试验中两个分支的竞争。Zhu 的第 3 节需要进一步量化见证字长，第 5 节还要约束任意输入。[会议版](https://doi.org/10.4230/LIPIcs.STACS.2016.34) · [完整预印本](https://arxiv.org/pdf/1501.02997) |
| Rote，MFCS 2025 | 便于核查严格切点的历史归属与既有放大构造，尤其是完整稿附录 A。其固定自动机结论针对 PFA 的输入参数，与本文固定 \(A\) 后研究 \(T_A(N)\) 的量词不同。[会议版](https://doi.org/10.4230/LIPIcs.MFCS.2025.86) · [完整稿](https://arxiv.org/pdf/2412.05198) |
| Gimbert–Mascle–Totzke，ICALP 2026 | 棋子路由按独立概率进行，目标是几乎必然地获胜。这里的对抗模型要求对手的每次合法路由都能处理。两者应分别讨论。[会议版](https://doi.org/10.4230/LIPIcs.ICALP.2026.180) |
| Lipin–Volkov，2026 | 同样称作 adversarial synchronization，但机器是 DFA，对手插入完整单词，目标是构成重置词。本文的对手在 NFA 中逐棋子选后继，参数是种群规模 \(N\)。检索这个相近题名时尤其容易混淆。[arXiv](https://arxiv.org/abs/2601.18362) |

## 一段可用于研讨会的英文介绍

Yifan Zhu studies how long a controller needs to bring every token of a finite population to a common target when an adversary resolves all transitions. The controller can inspect state counts and broadcast a single letter at each round. Zhu represents a fair probabilistic transition by the two orderings of its successors. After the adversary assigns tokens to orderings, the two public coordinate choices have a fixed average. Weighting them by the rejection probability of a suffix gives a deterministic winning move. The preprint uses this transfer to prove undecidability of polylogarithmic victory time and to exhibit fixed games whose times grow faster than every power of the logarithm and slower than every positive power of the population size. [Revised preprint](https://doi.org/10.5281/zenodo.24725963)

## 适合当场推导的三个问题

1. **三枚棋子怎样实现半整数的平均？** 两枚选 \([u,v]\)，一枚选 \([v,u]\)。两个公共位给 \((2,1)\)、\((1,2)\)。若后缀从 \(u,v\) 出发的拒绝概率分别是 \(1/4,3/4\)，两个势能分别为 \(5/4,7/4\)。控制者选择第一位，所得势能不超过两者的平均 \(3/2\)。这里的“第一位”指选择第一坐标，即位 \(0\)。
2. **用一个周期块猜最优概率会漏掉什么？** \(D_1\) 上预算为 5，\(a^2z\,az\) 的接受概率为 \(5/8\)。任意单一 \(a^kz\) 块反复使用只能达到至多 \(1/2\)。研讨时可以请听众指出，原稿命题 5.2 下界的哪一步仍能覆盖不等长的试验。[原稿第 5 节](https://github.com/guofudamo2007-lab/adversarial-population-victory-times/blob/v1.1.0/supplement/victory.tex#L391)
3. **为何少一层 Race 后会得到 \(N\log N\)？** 在首版明确给出的内层 \(D_1\) 上单独使用镜像构造。零号还多于一枚时，对手均分。恰余一枚时，把这枚棋子设为 \([1,0]\)，把所有一号棋子同时设为 \([2,1]\)。清空零号的那个公共位恰好只留一枚在一号。一块至少耗费对数轮，至多新收一枚棋子；控制者有达到同一总时间的策略。完整推导见定理 F。[数学笔记](horizon-note.md)

本指南整理于 2026 年 12 月 2 日。研究简报供展示，数学笔记给出证明。定理 F 附有可嵌入论文的英文 LaTeX 源码，所用环境为 proposition 与 proof。五字母转移表和验证程序可供逐项复算。[英文命题与证明](inner-d1-lemma.tex) · [15 状态转移表](inner-d1-game.json) · [复验程序](check-companion.py)
