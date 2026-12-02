/**
 * Manufacturer peak specifications, checked on 2026-11-18.
 * All three products are PCIe cards; never mix in H100 NVL or SXM specifications.
 * FP32 refers to non-Tensor, dense single precision. FP16 refers to dense Tensor
 * Core throughput. Neither is a measured application benchmark or tokens/second.
 * Board TDP is a maximum design power, not the card's constant actual draw.
 */
export const gpuCatalog = Object.freeze([
  Object.freeze({
    id: 'a100-80-pcie',
    name: 'NVIDIA A100 80GB PCIe',
    shortName: 'A100 80GB',
    memoryGB: 80,
    memoryType: 'HBM2e',
    tdpW: 300,
    fp32Tflops: 19.5,
    fp16DenseTflops: 312,
    bf16DenseTflops: 312,
    formFactor: 'PCIe',
    sourceUrl: 'https://www.nvidia.com/en-us/data-center/a100/',
    sourceLabel: 'NVIDIA A100 官方规格表 · 80GB PCIe 列',
    sourceUrls: [
      'https://www.nvidia.com/en-us/data-center/a100/',
      'https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/nvidia-a100-datasheet-us-nvidia-1758950-r4-web.pdf',
    ],
    checkedAt: '2026-11-18',
    notes: '80GB PCIe型号，300W；非400W SXM。FP16/BF16采用dense 312，未采用sparse 624。板卡参数不含CPU、内存、网络与冷却耗电。',
  }),
  Object.freeze({
    id: 'l40s',
    name: 'NVIDIA L40S',
    shortName: 'L40S 48GB',
    memoryGB: 48,
    memoryType: 'GDDR6 ECC',
    tdpW: 350,
    fp32Tflops: 91.6,
    // Preserve the value published in NVIDIA's full specification table.
    // Its listed sparse value (733) is not exactly twice 362.05; do not silently
    // infer 366.5 or use this field as a measured application performance score.
    fp16DenseTflops: 362.05,
    bf16DenseTflops: 362.05,
    formFactor: 'PCIe',
    sourceUrl: 'https://www.nvidia.com/en-us/data-center/l40s/',
    sourceLabel: 'NVIDIA L40S 官方完整规格表',
    sourceUrls: ['https://www.nvidia.com/en-us/data-center/l40s/'],
    checkedAt: '2026-11-18',
    notes: '采用官网完整表的FP32 91.6与最大功耗350W。官网dense FP16/BF16列为362.05，而sparse列为733，二者不严格满足2倍关系；本项目保留官方列值并以FP32作为主对比口径。',
  }),
  Object.freeze({
    id: 'h100-pcie',
    name: 'NVIDIA H100 80GB PCIe',
    shortName: 'H100 80GB PCIe',
    memoryGB: 80,
    memoryType: 'HBM2e',
    tdpW: 350,
    fp32Tflops: 51.2,
    fp16DenseTflops: 756,
    bf16DenseTflops: 756,
    formFactor: 'PCIe',
    sourceUrl: 'https://resources.nvidia.com/en-us-hopper-architecture',
    sourceLabel: 'NVIDIA H100架构白皮书表3 + PCIe产品简报',
    sourceUrls: [
      'https://resources.nvidia.com/en-us-hopper-architecture',
      'https://www.nvidia.com/content/dam/en-zz/Solutions/gtcs22/data-center/h100/PB-11133-001_v01.pdf',
    ],
    checkedAt: '2026-11-18',
    notes: '原始80GB HBM2e PCIe卡，最大350W；非94GB H100 NVL，非700W SXM。白皮书表3的FP32为51.2，FP16/BF16为756 dense / 1513 sparse；此处只记录dense。',
  }),
]);

export const DEFAULT_GPU = 'l40s';

export const gpuMetricDefinitions = Object.freeze({
  fp32: '1 TFLOPS = 每秒1万亿次单精度浮点运算。此处是制造商理论峰值，可用于统一口径比较，不能直接换算成图像数、任务数或tokens/s。',
  fp16: 'FP16/BF16 dense Tensor Core峰值仅适用于相应矩阵运算；不能与FP32非Tensor数值混合相加或当作跨任务速度比。',
  aggregate: '多卡峰值相加只表示汇总理论容量；实际吞吐还受模型、批次、内存、互联、软件和占用率影响。总显存不是自动统一显存。',
  power: 'TDP/最大板卡功耗是设备设计上限。随负载变化的实际功耗曲线、主机与液冷辅助耗电需要另设情景假设或实测。',
});

/** Energy-model assumptions, deliberately separate from manufacturer facts. */
export const gpuScenarioAssumptions = Object.freeze({
  gpuIdleFraction: 0.2,
  serverOverheadKWPerFourGPUs: 0.25,
  source: '课程方案情景假设，非NVIDIA实测数据；实施前需用具体服务器和任务功率曲线校准。',
});
