# 开发与运行说明（DEV）

> 仓库根 `README.md` 是项目的**权威交接文档**（目标、边界、里程碑、风险）。
> 本文件只补充：**代码怎么跑、模块怎么分、离线能做什么**。

## 环境

- Python 3.10+
- 依赖安装：`pip install -r requirements.txt`
  - 离线模块只需 `numpy` / `scikit-learn` / `PyYAML`；
  - 真机采集/触控另需 `airtest-mobileauto` 等（见 `requirements.txt` 注释）。

## 运行与测试

```bash
pip install -r requirements.txt
python -m pytest tests/ -v          # 或 python -m unittest discover -s tests -t .
python examples/offline_demo.py     # 离线演示（合成数据）
```

CI：`.github/workflows/ci.yml`，推送后自动在 Python 3.10/3.11/3.12 上跑全部测试。

## 模块划分

| 目录 | 职责 | 离线可验证 |
|---|---|---|
| `configs/` | device / keypoints / roi / policy 四个 yaml | — |
| `perception/` | capture 截图、detect 像素→state、calibrate 坐标校准 | ✅（合成图/注入 device） |
| `control/` | actuator 触控执行、primitives 动作原语 | ✅（注入 fake device） |
| `policy/` | rules 规则行为树、model DAgger 小分类器 | ✅ |
| `logger/` | recorder 写 jsonl、events 事件检测 | ✅ |
| `analysis/` | metrics 指标、bot_model 对手建模、mine 错题本 | ✅ |
| `optimize/` | cem 参数搜索、league 联赛晋级 | ✅ |
| `run_match.py` | 主循环 + 状态机骨架 | ✅（注入假组件） |
| `bench_latency.py` | M1 延迟压测 | ✅（注入假组件） |

## 离线 vs 真机

- **离线可跑**：上述所有纯逻辑/算法部分，用合成数据或注入 fake device 验证。
- **必须真机（Windows + MuMu）**：真正连模拟器截图（`ScreenCapture.connect`）、真实颜色/亮度阈值标定、
  真实对局闭环回传 score。阈值等以实机标注为准，填 `configs/roi.yaml` 与 `docs/findings.md`。

## 常见命令

```bash
# 单跑某个测试
python -m pytest tests/test_metrics.py -v

# 延迟压测（需真机，先接 MuMu）
python bench_latency.py
```
