# GPU配置与三热汇模型

`hardwareConfiguration({gpuType='l40s',gpuCount=8,moduleCount=4})`把每模块GPU数量乘模块数量，使用`gpu-catalog.js`的PCIe厂家峰值，返回`gpu`、`totalGpuCount`、`peakFp32Tflops`、`peakBf16Tflops`、汇总`memoryGB`、`maxGpuKW`、`maxHostKW`、`maxItKW`、`perModuleMaxItKW`。

`simulate`只有显式传入`gpuType`时启用硬件模式。省略时保留旧`power`模式，旧保存方案仍能读取。`gpuCount`、`moduleCount`为非负整数；未知GPU ID回退到默认L40S。

功耗情景：GPU实际功率=总额定板卡功耗×(0.2+0.8×瞬时负载)；主机功率=每4GPU的0.25kW×模块数×(0.7+0.3×瞬时负载)；辅助功率=IT功率×6%+每模块0.08kW。厂家TDP与主机/负载模型分别记录；没有把TDP直接当作恒定实际用电。零参考负载下仍有闲置功耗，GPU数为零或模块数为零则停机无耗电。

`computeTflops`=FP32理论峰值×情景负载；`computeBf16Tflops`=BF16 dense Tensor理论峰值×情景负载。两个值代表负载加权的理论容量，不是实测吞吐，不能直接推断图片、token或具体作业完成量。`referenceComputeTflops`为FP32兼容别名。多卡显存为安装总容量，不代表统一显存。

回收热量仍为IT功率×90%，按温室→生活热水预热→低温公共空间采暖顺序分配。三个开关`greenhouseEnabled`、`hotWaterEnabled`、`spaceEnabled`决定相应需求是否纳入。

公共空间需求=`spaceArea×0.003kW/(m²·K)×max(0,20-室外温度)×占用系数`。白天8—22点系数1，其余时段0.25。夏季无采暖。其输送距离暂按生活热水连接直线距离+30m，用同一连续衰减模型。所有这些是方案假设，尚未考虑换热温度、流量、具体空调末端和真实路由；低温采暖不等于用低温余热直接制冷。

新增`spaceDemand`、`spaceInput`、`spaceUsed`、`spaceDeficit`、`spaceLossRate`、`spaceDistance`与`spaceDistanceSource`。守恒式：

```text
电网输入 = GPU功率 + 主机功率 + 辅助功率
可回收热量 = 温室用热 + 热水预热 + 空间采暖 + 管损 + 未利用散热
总需求缺口 = 三个热汇各自的未满足需求之和
```

`annualSamples(params)`返回288个点（12代表月×24小时），`weight`为该月天数。`annualEstimate`按weight积分，新增三个需求、投入、用热及缺口的年kWh值。`computeTflopsHours`和`computeBf16TflopsHours`为全年理论算力容量小时，保持精度口径分开。所有旧年度字段仍保留。
