<div align="center">

# 王者荣耀单机专项训练实验台

### 项目交接文档 · v1.0

在 Windows PC 上用 Python 驱动 MuMu 模拟器中的正版王者荣耀，**只打人机对战与训练营**，
基于「截图识别 + 模拟触控」，让**单个英雄**的操作水平可量化地逐步变强。

![version](https://img.shields.io/badge/version-v1.0-blue)
![platform](https://img.shields.io/badge/platform-Windows%20%2B%20MuMu-0078D6)
![python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![status](https://img.shields.io/badge/status-WIP-orange)

</div>

---

> [!NOTE]
> 本文件是项目的**唯一权威说明**，任何 AI 助手接手前必须完整读完。
> 以后开新对话，只要把本文件内容完整交给 AI，它就能接着干。

> 版本：v1.0 ｜ 建立日期：2026-12-11

---

## 📖 目录

- [0. 给 AI 助手的元指令（先读这节）](#0-给-ai-助手的元指令先读这节)
- [1. 项目目标与边界](#1-项目目标与边界)
- [2. 运行环境（物理布局）](#2-运行环境物理布局)
- [3. 已验证事实（含出处，勿凭记忆改动）](#3-已验证事实含出处勿凭记忆改动)
- [4. 可复用资产清单](#4-可复用资产清单)
- [5. 目录结构](#5-目录结构)
- [6. 数据规范](#6-数据规范)
- [7. 配置模板](#7-配置模板)
- [8. 主循环骨架](#8-主循环骨架)
- [9. 三个变强机制（实现规格）](#9-三个变强机制实现规格)
- [10. 里程碑与验收标准](#10-里程碑与验收标准)
- [11. 实验纪律](#11-实验纪律)
- [12. 已知风险与坑](#12-已知风险与坑)
- [13. 实测记录（AI 每次接手后填写）](#13-实测记录ai-每次接手后填写)
- [14. 待验证 TODO](#14-待验证-todo)
- [15. 备份约定](#15-备份约定)
- [16. 给 AI 的第一个任务](#16-给-ai-的第一个任务)
- [17. 参考链接](#17-参考链接)
- [附：给维护者的提醒](#附给维护者的提醒)

---

## 0. 给 AI 助手的元指令（先读这节）

1. **严格按里程碑推进**（见第 10 节）。一次只做当前里程碑，做完停下来报告实测数字，等人类确认再往下。
2. **禁止一次性生成整个项目**。禁止擅自扩大范围、重构无关模块。
3. **实测优先于文档**。如果现实与本文档冲突，以实测为准，并把结果写进第 13 节「实测记录」。
4. **不要下载预训练对战权重**（原因见第 4 节）。不要尝试抓包、逆向协议、读写游戏内存。
5. 不确定的地方标 `TODO` 并给出验证方法，**不要猜数值**。
6. 每次改动只动一个变量，并说明预期指标变化。
7. 所有新增依赖写进 `requirements.txt`，所有路径走配置文件，不许硬编码坐标。

---

## 1. 项目目标与边界

### 目标

在一台 Windows PC 上，用 Python 驱动 MuMu 模拟器里的正版王者荣耀，**只打人机对战和训练营**，让**单个英雄**的操作水平逐步变强，且每次提升都有可量化的指标支撑。

### 明确不做

- 真人对局、匹配、排位（一律不碰）
- 协议逆向 / 抓包 / 内存读写 / 注入游戏进程
- 通用多英雄 AI、5v5 团队协作
- 云端训练、大规模集群
- 迁移开悟沙盒的模型

### 硬约束

- 只用「截图识别 + 模拟触控」，不修改任何游戏数据
- 不使用他人预训练的对战策略权重
- 数据全部留在本地

---

## 2. 运行环境（物理布局）

```text
┌─────────────── 同一台 Windows PC ───────────────┐
│                                                 │
│  ① MuMu 模拟器窗口           ② Python 进程      │
│  ┌───────────────────┐      ┌────────────────┐  │
│  │ 虚拟安卓手机      │      │ AI 代码        │  │
│  │ 装着正版王者荣耀  │◄────►│ 截图→识别→决策 │  │
│  │ 游戏在这里运行    │ ADB  │ 在这里运行     │  │
│  └───────────────────┘      └────────────────┘  │
└─────────────────────────────────────────────────┘
                     ↕ 网络
        腾讯服务器（对战结算、驱动 bot 行为）
```

| 组件 | 位置 |
|---|---|
| 游戏进程 | MuMu 虚拟安卓系统内 |
| AI 代码 | 同机 Python 进程 |
| 截图 / 识别 / 推理 | 本机 CPU（有 N 卡可加速，但结构化特征方案 CPU 够用） |
| 操作指令 | Python → ADB → 模拟器 |
| **bot 的决策逻辑** | **腾讯服务器，读不到，只能从画面观察** |
| 所有数据与模型 | 本机硬盘，不上传 |

**不需要**：真手机、服务器、云算力、腾讯任何 AI 接口。

---

## 3. 已验证事实（含出处，勿凭记忆改动）

| # | 事实 | 出处 |
|---|---|---|
| 1 | MuMu 12 本体 ADB 端口 **16384**，多开依次 **+32**（0号16384 / 1号16416 / 2号16448） | [MuMu 官方](https://mumu.163.com/help/20230214/35047_1073151.html) |
| 2 | 端口为动态端口，16384 被占用会 +1（16385），但多开仍按 16384 基数 +32 | 同上 |
| 3 | 新版 MuMu（5.0）存在 adb 只认 `emulator-5554` serial 的兼容性问题 | [MAA issue #16071](https://github.com/MaaAssistantArknights/MaaAssistantArknights/issues/16071) |
| 4 | 查端口：多开器右上角 ADB / 设备诊断；也可用 MuMuManager 命令行 | [MuMu 开发者须知](https://mumu.163.com/help/20240807/40912_1086360.html) |
| 5 | **MuMu 12 上 minicap 不可用**：`minicap.so is 32-bit instead of 64-bit`（模拟器 API 升到 32，Airtest 只修了 31） | [Airtest issue #1236](https://github.com/AirtestProject/Airtest/issues/1236) |
| 6 | 同 issue 中 javacap 也报 `socket connection broken`；**把 Yosemite.apk 换成 1.1.0.302 旧版后 javacap 恢复正常** | 同上 |
| 7 | 退回 adbcap 会有警告 `Currently using ADB screenshots, the efficiency may be very low` — 出现这条说明走了最慢路径，必须修 | 同上 |
| 8 | Airtest 官方：**大部分模拟器必须指定 `cap_method=JAVACAP`**；黑屏勾 use javacap，仍失败再勾 use adb orientation | [Airtest 文档](https://airtest.doc.io.netease.com/IDEdocs/3.2device_connection/2_emulator_connection/) |
| 9 | 部分模拟器点不动 → 改用 **ADBTOUCH**；Yosemite.apk 可能需手动安装；模拟器自带 adb 要与 Airtest 的 adb 版本统一（Airtest 自带 adb 40） | 同上 |
| 10 | autowzry 官方安装要求：分辨率 **960×540**（或 1920×1080），开启模拟器 ADB | [autowzry 文档](https://cndaqiang.github.io/wzry.doc/guide/install/) |
| 11 | 绝悟 1v1 论文的**动作预测间隔为 133ms**，原文称"约等于业余高手反应时间" → **10Hz 决策足够，不必追求超人手速** | [论文解读](https://zhuanlan.zhihu.com/p/100239505) |
| 12 | 官方英雄练习场：入口 对战→训练营→英雄练习场，三模式 **基础练习 / 仿真训练 / 能力测试** | [官方公告](https://pvp.qq.com/m/m201606/newCont.shtml?G_Biz=18&tid=587123) |
| 13 | **仿真训练局内左上角有控制台：快速升级、获得金币、无冷却、无敌、立即复活** | [官方公告](https://pvp.qq.com/web201605/newsDetail.shtml?G_Biz=18&tid=586794) |
| 14 | **木偶可一键摆放到固定位置**；仿真训练可选 AI 难度 | [官方公告](https://pvp.qq.com/web201605/newsDetail.shtml?G_Biz=18&tid=586757) |
| 15 | 训练营可自设双方等级、金币、冷却、BUFF、大小龙 | [百度经验](https://jingyan.baidu.com/article/ea24bc39f064869b62b331d6.html) |
| 16 | 官方移动靶练法：**打野怪，打中后野怪会移动，借此练预判；不要买装备否则两下就打死** | [官方马可教学](https://pvp.qq.com/m/m201606/newCont.shtml?tid=452638) |
| 17 | 体验服公告：训练营木偶血条已与英雄血条统一，支持护盾/受控状态显示 → 血条识别阈值需按当前版本重标 | [体验服公告](https://pvp.qq.com/cp/a20161116tyf/newsDetail.shtml?id=630589) |
| 18 | 开悟比赛亚军队资源为 **1024 CPU core 采样 + 8core/1GPU 训练**，一个配置常跑 24h；OpenAI Five 为 172800 core + 1440 GPU | [复盘](https://zhuanlan.zhihu.com/p/654972230) |

> [!WARNING]
> 第 12~17 条来自 2022~2024 年公告，**控制台选项与 UI 以当前客户端实际为准**，接手后先截图确认。

---

## 4. 可复用资产清单

### 4.1 项目现状（2026-12 核实）

| 项目 | 状态 | 用途 |
|---|---|---|
| [cndaqiang/autowzry](https://github.com/cndaqiang/autowzry) | **715★，2025-10-26 已归档只读，主分支代码被清空**，代码需从 Releases / tag / fork 取 | 状态机与异常处理参考 |
| [tomcat927/AirTest_MobileAuto_WZRY](https://github.com/tomcat927/AirTest_MobileAuto_WZRY) | autowzry 的 fork，代码完整（`wzry.py`/`wzyd.py`），GPLv3 | **可直接跑的成品**，5v5人机、自动选熟练度最低英雄、触摸模式 |
| [myBoris/wzry_ai](https://github.com/myBoris/wzry_ai) | 335★，**代码本体冻结在 2024-09**，2026 年的提交全是 README 改群号 | 视觉 AI 参考实现 |
| [learning_myBoris_wzry_ai](https://github.com/cndaqiang/learning_myBoris_wzry_ai) | 学习笔记，把流程/动作/奖励讲透 | **优先读这个** |
| [FengQuanLi/WZCQ](https://github.com/FengQuanLi/WZCQ) | scrcpy+minitouch+策略梯度，作者自称试验阶段 | 半自动数据录制机制 |
| [p9s/autowzry-agent](https://github.com/p9s/autowzry-agent) | `pip install qmoba-agent` 0.1.0，Alpha，无预训练策略 | 数据管道骨架 |
| [airtest-mobileauto](https://pypi.org/project/airtest-mobileauto/) | 2.2.0.1，MIT，Production/Stable，能启停 MuMu | **执行层首选** |
| [jstzwj/HonorOfKingsObjectDetection](https://github.com/jstzwj/HonorOfKingsObjectDetection) | 1★，2021-01，**标签未标完** | 采集/标注脚本 |
| [wty-yy/kaiwu_taichu](https://github.com/wty-yy/kaiwu_taichu) | 142★，2026-12-10 更新，全国一等奖代码 | **沙盒，格式不兼容，仅作算法参考** |

### 4.2 要拿的（省 30~40% 工作量）

| 拿什么 | 来自 | 省掉什么 |
|---|---|---|
| 血条 HSV 抠图算法 | `wzry_ai/getReword.py` | 读血量的方法（改阈值即可） |
| 动作空间定义 | `wzry_ai/wzry_env.py` | 从零设计动作（抄结构后降维） |
| 坐标百分比校准工具 | `wzry_ai/showposition.py` | 校准工具 |
| 半自动录制机制 | WZCQ：按键接管时记人类操作，否则记 AI 操作 | DAgger 数据管道 |
| 采集+标注流水线 | `yolo_collect.py` + `label.sh` | 截图标注脚手架 |
| 数据收集→标记→训练→对战脚本 | QMobaAgent `scripts/` | 工程骨架 |
| 状态机流程与异常守护 | autowzry / fork | 两年打磨的流程逻辑 |
| `death.onnx` / `start.onnx` | [wzry_ai Release](https://github.com/myBoris/wzry_ai/releases/tag/model)（各 112MB） | 死亡/开局判别（**需实测是否仍准**） |

### 4.3 不要拿的

- ❌ WZCQ / ResnetGPT 的网盘对战权重：2020~2021 年、1080×2160 分辨率、旧版 UI，**输入分布完全不同，加载等于随机输出**，且链接大概率失效
- ❌ 开悟 / kaiwu_taichu 的权重：4008 维结构化观测，与本项目视觉输入不兼容；且比赛模型外传涉违约
- ❌ 任何付费"脚本"：都是这些免费开源代码

### 4.4 为什么必须自采数据

数据绑定「你的分辨率 + 你的按键布局 + 你的英雄 + 当前版本 UI + 你的打法」，任一条件变化即失效。**但量不大：结构化特征方案 500~2000 标注帧即可起步。**

---

## 5. 目录结构

```text
wzry-lab/
├── README.md               # 本文件，唯一权威说明
├── requirements.txt
├── .gitignore
├── configs/
│   ├── device.yaml         # 端口/分辨率/cap_method/touch_method
│   ├── keypoints.yaml      # 百分比坐标
│   ├── roi.yaml            # 识别区域
│   └── policy.yaml         # ★可搜索参数（CEM 只改这个）
├── perception/
│   ├── capture.py          # 截图 + 时间戳 + 延迟统计
│   ├── detect.py           # 像素 → state
│   └── calibrate.py        # 点击输出百分比坐标
├── control/
│   ├── actuator.py         # 底层触控
│   └── primitives.py       # move/skill/attack/recall
├── policy/
│   ├── rules.py            # 行为树，读 policy.yaml
│   └── model.py            # 小分类器
├── logger/
│   ├── recorder.py
│   └── events.py           # 事件检测
├── analysis/
│   ├── metrics.py
│   ├── mine.py             # 错题截取
│   └── bot_model.py
├── optimize/
│   ├── cem.py
│   └── league.py
├── run_match.py
├── bench_latency.py        # M1 交付物
├── data/                   # ★不进 git
│   ├── logs/               # jsonl
│   ├── frames/             # ROI 裁剪图
│   └── bad_cases/
├── weights/                # 小模型进 git（几十KB~几MB）
├── backups/                # 配置快照、指标报表、里程碑存档
└── docs/
    └── findings.md         # 实测记录
```

### .gitignore

```gitignore
data/
*.jpg
*.png
*.npz
*.mp4
__pycache__/
.venv/
*.log
# 例外：模板图和小模型要进版本控制
!configs/templates/*.png
!weights/*.pkl
!weights/*.onnx
```

> [!NOTE]
> 大文件（>50MB）走 Release 或网盘，**不要提交截图和原始日志**。

---

## 6. 数据规范

### 6.1 state（每帧，10Hz）

```json
{
  "t": 1234.56,
  "match_id": "20261211_001",
  "cfg_id": "cem_g3_c07",
  "me":    {"hp": 0.72, "lv": 4, "cd": [0.0, 3.2, 12.1], "gold": 1200},
  "enemy": {"hp": 0.45, "visible": true, "dx": 320, "dy": -80, "dist": 330, "casting": false},
  "lane":  {"my_minions": 3, "foe_minions": 2, "tower_dist": 850},
  "phase": "laning"
}
```

**关键设计**：王者视角跟随自己，我方永远在屏幕中心 → `dx/dy` 直接用「敌方血条框中心 − 屏幕中心」的像素差，**不需要世界坐标系**。

### 6.2 各字段提取方法

| 字段 | 方法 |
|---|---|
| `hp` | 血条 ROI → HSV 掩码 → 最右非零列 / 总宽 |
| `dx/dy/dist` | 敌方**血条**模板匹配或 YOLO 框中心（血条比英雄模型稳定，不受皮肤影响） |
| `cd` | 技能图标 ROI 暗化比例，或 OCR 读秒 |
| `casting` | 技能特效 ROI 亮度/颜色突变 |
| `minions` | 小地图 ROI 找色计数（先粗略） |

### 6.3 action

```json
{"move": 1, "angle": 135, "skill": null, "skill_angle": 0, "attack": true, "recall": false}
```

**降维要求**：移动方向离散成 **8 方向**（不要 360 度）；技能方向如需细分，参考开悟经验从 42 份降到 14 份再插值。

### 6.4 事件定义（错题本触发器）

| 事件 | 触发条件 |
|---|---|
| `death` | 我方 hp 由 >0 变 0 |
| `skill_miss` | 释放技能后 0.8s 内敌方 hp 无下降 |
| `tower_hit` | `tower_dist < 700` 且我方 hp 单帧掉 >0.05 |
| `bad_trade` | 2s 窗口内（敌方掉血 − 我方掉血）< −0.15 |
| `miss_cs` | 兵线内可补刀小兵死亡且我方未攻击 |

命中即保存 `[t-3s, t+1s]` 到 `data/bad_cases/{event}/{match}_{t}.npz`。

### 6.5 存储策略（体积控制）

| 内容 | 体积 |
|---|---|
| 结构化日志 | 一局约 2~3 MB |
| **全屏截图全存** | **一局 1.8 GB ← 禁止** |
| ROI 裁剪 + 事件片段 | 一局约 12 MB |

规则：**只存事件片段 + 1% 随机抽样，且存 ROI 裁剪图而非全屏。**

---

## 7. 配置模板

### configs/device.yaml

```yaml
adb_host: 127.0.0.1
adb_port: 16384          # TODO 实测确认，多开 +32
resolution: [1920, 1080] # 或 [960, 540]
cap_method: JAVACAP      # MuMu12 上 minicap 不可用
touch_method: MAXTOUCH   # 失败依次退 ADBTOUCH
ori_method: ADBORI       # 黑屏/方向异常时启用
decision_hz: 10
```

### configs/policy.yaml（★CEM 搜索空间）

```yaml
engage_hp:    {value: 0.60, min: 0.30, max: 0.90}
retreat_hp:   {value: 0.25, min: 0.10, max: 0.45}
skill_dist:   {value: 500,  min: 250,  max: 800}
lead_time:    {value: 0.30, min: 0.05, max: 0.60}
tower_safe:   {value: 850,  min: 600,  max: 1200}
recall_hp:    {value: 0.25, min: 0.15, max: 0.40}
```

### configs/keypoints.yaml（百分比，非绝对像素）

```yaml
joystick_center: [0.18, 0.72]
skill_1: [0.82, 0.78]
skill_2: [0.90, 0.62]
skill_3: [0.93, 0.45]
attack:  [0.88, 0.88]
recall:  [0.06, 0.90]
# TODO 用 calibrate.py 实测填写
```

---

## 8. 主循环骨架

```python
prev = None
while in_match():
    t0 = now()
    img = capture()                    # JAVACAP
    s   = detect(img)                  # → state dict
    a   = policy(s, cfg)               # rules 或 model
    act(a)                             # MAXTOUCH / ADBTOUCH
    ev, trade = detect_events(prev, s, a, window)
    log(s, a, ev, trade, cfg_id, match_id)
    if human_override():               # pynput 监听键盘
        log_label(s, human_action())   # DAgger 标签
    if ev: save_clip(window)
    prev = s
    sleep_to_next_tick(t0, hz=10)
```

**所有等待用「轮询识别 + 超时」，禁止 `sleep(5)` 硬等。**

---

## 9. 三个变强机制（实现规格）

> [!TIP]
> 核心认知：**局数本身不带来提升。纯模仿学习的上限就是示范者水平。** 要突破必须靠下面三条曲线叠加。

### 9.1 机制A：对手建模（最高杠杆）

bot 是固定策略 → 可拟合。

**标签从画面反推**：

| bot 动作 | 反推规则 |
|---|---|
| advance / retreat | `dist` 在 200ms 内减小/增大超阈值 |
| strafe | `dist` 不变但 `dy` 变化 |
| skill | `casting` 特效出现 |
| attack | 敌方 hp 不变而我方 hp 下降 |

```python
X = df[["dist","my_hp","foe_hp","my_casting","my_minions","tower_dist"]]
y = df["foe_action_next_300ms"]
clf = GradientBoostingClassifier().fit(X_train, y_train)
```

**验收**：held-out 准确率 + 混淆矩阵。**找它哪个行为最可预测**（通常"血量低于X必撤退"），那就是 exploit 点。

**进阶**：bot 模型 + 简化血量/位移动力学 = 自制仿真器 → 训练搬到离线跑百万步，**这是绕开"一天几十局"采样瓶颈的唯一硬核办法**。

### 9.2 机制B：参数自动搜索（单机最划算）

```python
mean, std = init_from_yaml(), 0.15
for gen in range(8):
    pop = [clip(mean + std*randn(d)) for _ in range(12)]
    scores = [mean(run_episodes(cfg, n=20)) for cfg in pop]  # 短回合
    elite = top_k(pop, scores, k=4)
    mean, std = elite.mean(0), elite.std(0) + 0.02
```

**算力预算（必须用短回合）**：

- 整局：12配置 × 5局 × 15分钟 = **15 小时，跑不动**
- 短回合（单人训练+立即复活，首次对拼结束即重开，20~30秒）：12 × 20 × 30s ≈ **2 小时**，一晚可跑 3~4 代

**评分函数**：

```text
score = trade_net + 2*hit_rate - 3*deaths + 0.5*tower_progress
```

### 9.3 机制C：错题本 + DAgger

1. `pynput` 监听键盘，人按 WASD/123 即接管
2. **只把接管帧 + 错题片段入库**，不要全录
3. 训练输入 = state 向量（约 20 维，**不是原图**），输出 = 移动 8 类 + 上/撤 2 类
4. **500~2000 标注帧起步**，小 MLP 秒级训完
5. 技能朝向、连招时序继续交给规则，**一轮只解决一类错误**

### 9.4 机制D：联赛晋级（防退化）

```python
def promote(candidate, champion):
    c = mean(run_episodes(candidate, n=20, config=FROZEN))
    b = mean(run_episodes(champion,  n=20, config=FROZEN))
    h = mean(run_episodes(candidate, n=10, config=HELD_OUT))
    return c > b and h > b * 0.9
```

过不了不上线，checkpoint 全部保留。

### 9.5 可抄的省资源技巧（来自开悟亚军复盘）

- 动作空间降维：技能方向 42 → 14 份再插值
- **FC + GRU 混合 3:1**：资源少时纯大 LSTM 极易过拟合
- **action loss 治"站着不动"**：把 no-action 的 mask 加进损失，1 小时训练即可规避
- **情景奖励**：关键场景给离谱的大奖励值，变相扩增稀疏样本
- gamma 从 0.995 逐步到 0.9975（约覆盖 52 秒未来奖励），别一开始拉满

---

## 10. 里程碑与验收标准

### M1 · 通路（半天）★ 失败就停下排查，不要往下做

- 任务：连接 MuMu，截图，点击一个已知按钮
- 交付：`bench_latency.py` + 三个数字
- **验收**：截图 ≤50ms、单次点击 ≤30ms、整循环 ≤150ms
- 排查：出现 `Currently using ADB screenshots` → 换 Yosemite.apk 1.1.0.302；点不动 → 换 ADBTOUCH；offline → 统一 adb 版本

### M2 · 感知（1 天）

- 任务：实时输出双方 hp、dist、cd
- 交付：`calibrate.py` + 填好的 keypoints/roi
- **验收**：血量读数与目视误差 <5%；敌方距离方向判断正确率 >90%

### M3 · 纯规则自动打（2~3 天）

- 任务：状态机跑完「大厅→选人→加载→局内→结算→回大厅」
- 交付：`run_match.py` + 异常守护
- **验收**：连续 5 局无人工干预完成；闪退/断线/更新弹窗能自恢复

### M4 · 日志与指标（1 天）

- 交付：jsonl 日志 + `metrics.py` 报表 + 错题本目录
- **验收**：能输出命中率/换血净值/死亡数/推塔时间；事件片段可回放

### M5 · 第一次量化提升（1 天）

- 任务：CEM 搜 6~8 个参数（短回合）
- **验收**：评分相对基线提升 ≥15%，且 held-out 配置不退化

### M6 · 模型与对手建模（后续）

- DAgger 分类器 + bot 行为模型 + 混淆矩阵分析
- **验收**：至少定位 1 个可复现的 bot exploit

> [!IMPORTANT]
> **M1~M4 与 AI 无关，全是工程。先证明手和眼可用，再谈大脑。**

---

## 11. 实验纪律

1. **固定一切变量**：同英雄、同对手英雄、同 AI 难度、同出装、同分辨率
2. `cfg_id` 与完整配置**必须写进每条日志**，否则数据不可比
3. **一次只改一个变量**
4. **每轮留一组 held-out 配置**（换 bot 难度或对手英雄，仍全是 bot）
5. **无冷却/无敌只用于加速采样，评估必须全部关闭** —— 否则学到的是正常局放不出来的连招
6. 用 **10 秒级回合指标**驱动迭代，胜负只做最终验收

---

## 12. 已知风险与坑

| 风险 | 说明 | 对策 |
|---|---|---|
| 截图延迟 | MuMu12 minicap 坏、javacap 可能需降级 Yosemite | M1 必须压测 |
| 多点触控 | 「推摇杆+放技能」同时按最易失败 | 依次试 MAXTOUCH→ADBTOUCH，记录实测 |
| 版本更新 | UI 一改模板匹配失效 | 模板图进 git，标注版本号 |
| 分辨率漂移 | 改一次全部坐标作废 | 锁死分辨率，用百分比坐标 |
| 指标 hacking | 奖励设"打伤害"→学会贴脸亏血 | **用零和/净值** |
| 策略退化 | 修好A崩了B | 联赛晋级门槛 |
| 域偏移 | 无冷却下训的连招正常局放不出 | 评估关作弊选项 |
| **账号合规** | 协议禁止第三方工具接入（6.4/6.5），即使只打人机 | 自行承担；只打人机/训练营，绝不碰真人局 |

> [!WARNING]
> **账号合规**：游戏协议禁止第三方工具接入（6.4/6.5），即使只打人机也存在风险，请自行承担。**只打人机 / 训练营，绝不碰真人局。**

---

## 13. 实测记录（AI 每次接手后填写）

| 日期 | 里程碑 | 项目 | 实测值 | 结论 |
|---|---|---|---|---|
| | M1 | adb 端口 | | |
| | M1 | 截图耗时 | | |
| | M1 | 点击耗时 | | |
| | M1 | 可用 touch_method | | |
| | M2 | 血条 HSV 阈值 | | |
| | M2 | death.onnx 是否仍准 | | |

---

## 14. 待验证 TODO

- [ ] 本机 MuMu 实际 ADB 端口（可能是 `emulator-5554` 形式）
- [ ] 哪个 `touch_method` 可用、多点触控是否稳
- [ ] `death.onnx` / `start.onnx` 在当前版本是否仍准确
- [ ] 训练营控制台按钮的实际位置与选项
- [ ] 当前版本血条颜色阈值（木偶血条已统一）
- [ ] 当前版本键位布局百分比坐标

---

## 15. 备份约定

**进 git**：`README.md`、`configs/*.yaml`、模板图、`weights/` 小模型（几十KB~几MB）、`docs/findings.md`、指标报表 csv

**不进 git**：`data/` 全部、截图、原始日志、视频

**大文件**（>50MB，如 onnx）：走 GitHub Release 或网盘，在 `docs/findings.md` 记下载位置与 sha256

**命名**：`backups/m3_20261215/`（里程碑_日期），内含当时的 configs 快照 + 指标报表

---

## 16. 给 AI 的第一个任务

> 阅读 README.md。**本次只做 M1**：
>
> 1. 用 `airtest-mobileauto` 连接 MuMu，端口先从 16384 试，失败则报告 `adb devices` 实际输出
> 2. 写 `bench_latency.py`，测 100 次截图、100 次点击的耗时分布（p50/p95）
> 3. 依次尝试 `cap_method=JAVACAP` 与 `touch_method=MAXTOUCH/ADBTOUCH`，记录哪种组合可用
> 4. 若出现 `Currently using ADB screenshots` 警告，明确指出并给出 Yosemite.apk 降级方案
> 5. 把结果填进 README.md 第 13 节实测记录表
>
> **不要写状态机、不要写模型、不要下载任何预训练权重。做完 M1 停下等我确认。**

---

## 17. 参考链接

**环境与工具**

- MuMu ADB 端口规则：https://mumu.163.com/help/20230214/35047_1073151.html
- MuMu 开发者须知：https://mumu.163.com/help/20240807/40912_1086360.html
- Airtest 模拟器连接：https://airtest.doc.io.netease.com/IDEdocs/3.2device_connection/2_emulator_connection/
- Airtest MuMu12 截图 issue：https://github.com/AirtestProject/Airtest/issues/1236
- airtest-mobileauto：https://pypi.org/project/airtest-mobileauto/

**可复用代码**

- autowzry（已归档）：https://github.com/cndaqiang/autowzry
- autowzry 可用 fork：https://github.com/tomcat927/AirTest_MobileAuto_WZRY
- wzry_ai：https://github.com/myBoris/wzry_ai
- wzry_ai 学习笔记：https://github.com/cndaqiang/learning_myBoris_wzry_ai
- WZCQ：https://github.com/FengQuanLi/WZCQ
- QMobaAgent：https://github.com/p9s/autowzry-agent
- YOLO 采集脚本：https://github.com/jstzwj/HonorOfKingsObjectDetection

**算法参考**

- 绝悟 1v1 论文解读（133ms）：https://zhuanlan.zhihu.com/p/100239505
- 开悟亚军复盘（省资源技巧）：https://zhuanlan.zhihu.com/p/654972230
- kaiwu_taichu（沙盒，仅参考）：https://github.com/wty-yy/kaiwu_taichu
- Agnes RSI 报告（剧本迭代思路，无代码）：https://github.com/AgnesAI-Labs/Agnes-RSI-Framework-Honor-of-Kings

**游戏内训练场**

- 英雄练习场介绍：https://pvp.qq.com/m/m201606/newCont.shtml?G_Biz=18&tid=587123
- 仿真训练控制台：https://pvp.qq.com/web201605/newsDetail.shtml?G_Biz=18&tid=586794
- 木偶一键摆放：https://pvp.qq.com/web201605/newsDetail.shtml?G_Biz=18&tid=586757
- 移动靶练法：https://pvp.qq.com/m/m201606/newCont.shtml?tid=452638

---

## 附：给维护者的提醒

> [!TIP]
> **先只维护这一个文件就够了。** 等 M1 有实测结果了，再让 AI 往里加代码，别一开始就让它生成一堆文件。

> [!IMPORTANT]
> **第 13 节那张空表是这份文档最值钱的地方。** AI 每次换人、换对话都会失忆，但只要实测数字填在表里，下一个 AI 就不会重复踩坑。

### 日常维护约定

1. **修改本文档时，记得同步更新顶部的版本号与日期**（当前：v1.0 / 2026-12-11）。
2. **新增或调整章节后，顺手更新上面的「📖 目录」**，保证锚点可跳转。
3. **提交信息建议使用前缀**：`docs:`（文档）、`feat:`（新功能）、`fix:`（修复）、`refactor:`（重构）。
4. **每次开始新一轮对话**，先把本文件（`README.md`）完整提供给 AI，它就能无缝接手。
5. **公开仓库注意事项**：不要提交 token、账号密码、游戏截图与原始日志；`.gitignore` 已屏蔽常见项，提交前再核对一遍。
6. **改文件的方式**：GitHub 网页版 → 进入本仓库 → 点击 `README.md` → 右上角铅笔 ✏️ 编辑，或 **Add file → Create new file** 新建文件，改完 `Commit changes`。

---

*文档结束。修改本文档时请更新顶部版本号与日期。*
