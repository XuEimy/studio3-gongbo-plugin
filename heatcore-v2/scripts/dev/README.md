# 开发用脚本

在 `heatcore-v2/` 目录下运行，开发服务器要先开着（http://127.0.0.1:5173）。都用无界面 Chrome，截图写进 `_shots/`，Chrome 配置放在 `.cdp-profile/`，用完可以删。

- `cdp_shot.mjs <url> [宽] [高]`：截一张页面图。
- `cdp_flow.mjs <url> [宽] [高]`：按环境变量 `STEPS`（JSON 数组）依次执行点击或脚本，每步截图，并打印面板标题。
- `cdp_probe.mjs <url> [宽] [高]`：同上，但步骤从 `_steps.json` 读；每步可带 `probe` 表达式，把结果打印出来；环境变量 `SETTLE` 设置载入后等多久（毫秒，默认 4500，设 0 可以截开场动画）。

步骤示例（`_steps.json`）：

```json
[{ "name": "B 站", "js": "document.querySelector(.station-tag[data-station=B]).click()", "wait": 2600 }]
```

`patches/`：这段时间改首页、3D 场景用过的一次性修改脚本，已经全部应用到 `src/` 里，只留作记录，不用再运行。
