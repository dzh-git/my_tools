# Agilent 离子泵与 4UHV 控制器：电压、电流、压力关系

整理日期：2026-11-28

> 已核对 Agilent 产品页、泵手册原图及控制器技术规格、降压阈值和设备编号。曲线为人工读图重绘，不是原厂图像文件或控制器精确标定。使用前应核对实际固件版本、泵铭牌及原厂手册。

## 1. 设备信息

| 参数 | P1 | P2 |
|---|---|---|
| Part Number | 9191210 | 9191115 |
| 产品系列 | VacIon Plus 40 | VacIon Plus 20 |
| 额定抽速 | 40 L/s | 20 L/s |
| 泵型 | Diode | Diode |
| 永磁体 | 铁氧体 | 铁氧体 |
| 高压极性 | 正 | 正 |
| 控制器可选电压 | +3、+5、+7 kV | +3、+5、+7 kV |

控制器：Agilent 4UHV 4 × 80 W POS，四个独立正高压输出通道。不同泵型的电流—压力灵敏度不同，不能直接根据两台泵电流大小判断其压力高低。

## 2. 控制器参数

| 参数 | 原厂规格 |
|---|---:|
| 单通道最大输出功率 | 80 W |
| 最大输出电压 | +7000 V |
| 输出电压精度（7 kV） | ±5% |
| 短路电流 | 40 mA |
| 电流测量范围 | 10 nA～100 mA |
| 电流测量精度 | ±6% |
| 电压测量分辨率 | 100 V |
| 电流测量最小分辨率 | 10 nA |

参考：4UHV User Manual，第164–165页，Figure 44（此前记录的页码）。

输出受功率及限流约束，电功率 P = U × I。理想80 W功率上限对应7 kV时约11.43 mA、5 kV时16 mA、3 kV时约26.67 mA；这些是理论上限而非实际控制器限流设定。高负载时输出电压可能下降，短路时电压趋近零。

此前回答对 Figure 44 的近似重绘数据如下（仅供理解趋势，**未经重新读图验证，不宜用于数值计算**）：

| 电流 (mA) | 电压 (kV) |
|---:|---:|
| 0 | 7 |
| 5 | 7 |
| 10 | 7 |
| 12 | 6.1 |
| 15 | 5 |
| 20 | 3.8 |
| 25 | 3.2 |
| 30 | 2.7 |
| 35 | 2.3 |
| 40 | 2 |

最后一点不是短路工作点；表中的四舍五入值也可能略超过80 W，实际输出应以原厂曲线为准。

### 2.1 FIXED 与 STEP 模式

FIXED：固定设定电压，实际输出仍受电源功率限制。
STEP：原厂 H.00 手册显示，启动先施加7 kV约5秒，随后根据工作电流及所选泵型进行调压。

| 降压切换 | P1 | P2 |
|---|---:|---:|
| 7 kV → 5 kV | 220 μA | 200 μA |
| 5 kV → 3 kV | 6.7 μA | 2.7 μA |
| 泵型设置 | 75-55-40 Diode | 20 Diode |
| Device Number | 9 | 10 |

参考：4UHV User Manual，第174、176页，Table 3、Table 5（已核对 H.00 版）。
上述仅为降压阈值，不应直接用作反向升压阈值。

## 3. 电流—真空压力关系

稳定工况可用经验形式表示：

$$I_{ion}=K(U)p^n$$

其中 I_ion 为正常抽气离子电流，p 为压力，U 为工作电压，K(U) 为泵型及电压相关系数，n 为经验指数，通常接近1但非恒定。

### 3.1 P1 — 9191210，VacIon Plus 40 Diode

![P1 电流—压力重绘图](figures/p1_current_pressure.svg)

已核对原厂手册 87-900-105-01 (G)，2016-02，第60页 Figure 13。原图仅显示一条曲线，未标注对应电压；不能据此推断三档电压关系。[查看原厂图](https://www.agilent.com/cs/library/usermanuals/public/VacIon_Pumps_40_55_75_Manual.pdf#page=60)。

### 3.2 P2 — 9191115，VacIon Plus 20 Diode

![P2 电流—压力重绘图](figures/p2_current_pressure.svg)

已核对原厂手册 87-900-106-01 J.00，2025-03，第210页 Figure 36。原图明确标注 7 kV、5 kV、3 kV，电压越高，同一压力下的典型电流越大。[查看原厂图](https://www.agilent.com/cs/library/usermanuals/public/VacIon%20Plus%2020%20pump.pdf#page=210)。

### 3.3 人工读图数据

原图横轴为压力（mbar），纵轴为电流（A），均为对数坐标。以下数值为本次重新读图后取整的参考值，SVG 使用相同数据并以双对数折线表示。仅展示 1e-8～1e-4 mbar 区间；高压大电流工况受到电源功率限制，实际不一定能维持指定电压。不得把这些点当作控制器内部换算数据。

| 压力 (mbar) | P1 参考电流 | P2 3 kV | P2 5 kV | P2 7 kV |
|---:|---:|---:|---:|---:|
| 1e-8 | 1.4 μA | 0.9 μA | 1.2 μA | 1.5 μA |
| 1e-7 | 20 μA | 11 μA | 15 μA | 19 μA |
| 1e-6 | 240 μA | 120 μA | 160 μA | 200 μA |
| 1e-5 | 3.0 mA | 1.5 mA | 2.0 mA | 2.5 mA |
| 1e-4 | 45 mA | 20 mA | 27 mA | 36 mA |

单位：1 mbar = 100 Pa；1 mA = 1000 μA。

## 4. 微放电与压力跳变

离子泵控制器通过测得的电流间接推算真空压力。测量值可以概念性拆分为：

$$I_{measured}=I_{ion}+I_{leakage}+I_{interference}$$

- 正常电离电流与气体压力相关。
- 漏电、微放电、瞬态电磁串扰等可能形成额外测量电流。
- 控制器若将额外电流当成正常离子电流，压力读数可能虚高。
- STEP 模式电压切换也可能影响电流和压力显示。

此前查询的 VacIon Plus 20 手册提到漏电流可影响压力指示；4UHV Fast Response 技术资料讨论放电导致虚假压力报警的可能性。该机制支持排查假设，但不构成机台实际故障原因的证明。

## 5. 实验排查

建议同步记录 P1、P2 的输出电压、原始电流、换算压力、泵型设置、FIXED/STEP 模式及时间戳。若条件允许，使用独立真空计交叉验证。

| 现象 | 可能原因 |
|---|---|
| 电压稳定，电流瞬时增大，压力跳变 | 串扰、瞬时放电或真实放气 |
| 电压在3、5、7 kV之间切换 | STEP 调压 |
| 电压骤降、电流骤增 | 放电、过流或高压回路异常 |
| 电压电流稳定，仅软件压力跳变 | 通信、换算或软件异常 |
| 独立真空计同步检测到压力上升 | 支持真实压力变化 |
| 独立真空计无明显变化 | 支持电气干扰假设，但需考虑响应速度与安装位置 |

压力与电流并非两项相互独立的测量结果。不要在高压带电时改接电缆或探头；涉及高压回路的测试应遵守原厂安全规程。

## 6. 原厂资料与本地完整 PDF 下载（链接已核验）

1. [VacIon Plus 40/55/75 User Manual](https://www.agilent.com/cs/library/usermanuals/public/VacIon_Pumps_40_55_75_Manual.pdf#page=60) — Figure 13。
2. [VacIon Plus 20 User Manual](https://www.agilent.com/cs/library/usermanuals/public/VacIon%20Plus%2020%20pump.pdf#page=210) — Figure 36。
3. [4UHV Ion Pump Controller User Manual](https://www.agilent.com/cs/library/usermanuals/public/4UHV%20Ion%20Pump%20Controller.pdf#page=164) — 输出特性、STEP 模式、泵型配置。
4. [4UHV Ion Pump Controller Design to Optimize Pump Performance](https://www.agilent.com/cs/library/technicaloverviews/public/5991-8141EN.pdf) — 电压、电流、压力及漏电关系。

### 6.1 下载完整原厂 PDF 文件

仓库为公开仓库，原厂手册版权页明确限制未经授权的复制、再发布。这里不直接镜像完整 PDF 或原厂截图；已提供 [一键下载脚本](references/download_originals.py)，可从 Agilent 官网获取未修改的完整文件。

在仓库根目录运行（Python 3，无需额外依赖）：

```bash
python ion_pump_reference/references/download_originals.py
```

下载目标：`ion_pump_reference/references/originals/`，包含以下四个完整 PDF：

- VacIon_Plus_40_55_75_G_2016.pdf
- VacIon_Plus_20_J_2025.pdf
- 4UHV_Ion_Pump_Controller_H_2026.pdf
- 4UHV_Technical_Overview_5991-8141EN.pdf

脚本检查 PDF 文件头尾并输出 SHA-256；本次未实际运行下载脚本。官网文件可能更新，下载后请核对版本。该目录默认被 Git 忽略，避免误提交原厂版权材料。

## 7. 待核验

- 原厂产品页已确认 [P1 9191210](https://www.agilent.com/store/en_US/Prod-9191210/9191210) 和 [P2 9191115](https://www.agilent.com/store/ko_KR/Prod-9191115/9191115) 均为 Diode，仍需核对现场铭牌及控制器固件。
- 如需精确数值，向原厂索取校准曲线或对原图进一步数字化。
- 获取 P1 三档电压下的独立电流—压力曲线。
- 核对控制器的升压/降压阈值、滞回机制与压力换算方式。
- 使用实际测量及独立真空计确认微放电与压力跳变的关联。

