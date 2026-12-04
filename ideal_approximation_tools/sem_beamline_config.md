# 二维 SEM 束线 JSON 配置

在 [束线仿真](sem_beamline_2d.html) 中点击「保存当前配置」可以导出模板。也可以将下面的示例保存为 UTF-8 编码的 `.json` 文件，再点击「加载配置」。

```json
{
  "format": "sem-beamline-2d",
  "version": 6,
  "settings": {
    "beamCount": 3,
    "fwhm": 0.22,
    "beamPitch": 0.55,
    "divergence": 0,
    "particles": 1500,
    "showBeams": [true, true, true],
    "allowCrossHole": false
  },
  "elements": [
    {"id": "src", "type": "source", "name": "电子源", "z": 0, "dx": 0, "dz": 0},
    {"id": "gun", "type": "aperture", "name": "光阑", "z": 20, "dx": 0, "dz": 0, "diameter": 1.5, "thickness": 2, "channels": 1},
    {"id": "cl", "type": "lens", "name": "CL", "z": 58, "dx": 0, "dz": 0, "diameter": 0.48, "f": 95, "channels": "array"},
    {"id": "def", "type": "deflector", "name": "偏转器", "z": 130, "dx": 0, "dz": 0, "diameter": 3, "length": 24, "sensitivity_mrad_per_v": 0.05, "voltage_limit_v": 100, "voltage_v": 20},
    {"id": "sample", "type": "sample", "name": "样品面", "z": 230, "dx": 0, "dz": 0, "width": 3}
  ]
}
```

- `settings` 中的 `beamCount` 为束数（1–26），`fwhm` 为单束横向半高全宽（mm，`0.22` 即 220 μm），`beamPitch` 为束间距（mm），`divergence` 为发射角标准差（mrad），`particles` 为每束粒子数。可用 `showBeams` 控制画布显示，数组长度须等于束数。设 `allowCrossHole` 为 `true` 可开启跨孔追迹。
- 每个器件的 `id` 必须唯一。电子源和样品面的 ID 分别为 `src` 和 `sample`。坐标单位为 mm，实际坐标为 `X = dx`、`Z = z + dz`。标称 `z` 范围为 −50 至 600 mm，`dz` 范围为 −30 至 +30 mm。

| 器件类型 | 专用字段 |
| --- | --- |
| `source` 电子源 | 束数和发射参数统一填在 `settings`。 |
| `aperture` 光阑 | `diameter` 为通光孔直径，`thickness` 为沿 Z 的厚度，单位均为 mm。厚度填 `0` 时按薄孔处理。 |
| `lens` 透镜 | `diameter` 为通光孔直径，`f` 为焦距，单位均为 mm。 |
| `deflector` 偏转器 | `diameter` 和 `length` 为通光孔直径和长度（mm）。`sensitivity_mrad_per_v` 为偏转能力（mrad/V），`voltage_limit_v` 为电压上限（V），`voltage_v` 为有符号工作电压（V）。 |
| `sample` 样品面 | `width` 为有效窗口宽度（mm）。 |

光阑和透镜的 `channels` 填 `1` 表示单孔，填 `"array"` 表示孔数和孔距随入射束阵列变化。工作电压的绝对值须小于或等于电压上限。偏转角等于偏转能力乘以工作电压，本例为 1 mrad。界面导出的 `angle_mrad` 是计算值，手写时可省略。

## 实时调节与测量

- 左侧「实时偏转调节」直接调整各偏转器角度，工作电压同步计算；纵向截面与样品面强度图实时刷新。
- 纵向截面选「两点测距」，依次点击 A/B；距离由实际坐标计算，显示 L、ΔZ、ΔX。缩放/平移不会改变测量点物理坐标。「清除测距」删除标记。
- 开启「跨孔追迹」时只显示串扰总数、占比和到达样品面的数量，轨迹继续高亮，不展示明细表。
- 样品面实时强度图按实际到达有效窗口内的粒子进行 X 向分箱，全部束叠加。亮带在当前视野峰值归一化，曲线为相对全部发射粒子的线密度（%/mm）。可以输入视野中心与宽度（相对样品中心，单位 mm），或使用缩放按钮。由于当前模型只计算 X–Z，不包含 Y 分布，亮带不是二维圆形光斑或真实电流密度。
- 原 version 6 JSON 结构不变；测量、强度视野属于临时显示状态，不写入配置。
