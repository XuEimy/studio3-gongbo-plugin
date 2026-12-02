# 嘉定校区空间底稿

`campus.geojson` 是从 OpenStreetMap 上海地区提取物中裁剪与转换而成的数据库，依据 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。

署名：**© OpenStreetMap contributors**。原始数据与许可说明见 <https://www.openstreetmap.org/copyright>。

来源：Geofabrik 的 [`shanghai-261117.osm.pbf`](https://download.geofabrik.de/asia/china/shanghai-261117.osm.pbf)，下载于 2026-11-18。原始文件 MD5 为 `d6636be7af0d0c44feaf6f961564727f`，已核对。

## 覆盖范围

WGS84，经度 121.2000–121.2190、纬度 31.2788–31.2942，包含嘉定校区与少量周边环境。

- 150 个建筑多边形体块（不是经人工验收的全校楼栋清单）
- 375 段道路/步行路径
- 8 处水面多边形、18 段水道线
- 10 个运动场/跑道多边形
- 1 个真实校园边界

建筑、道路和水系几何均来自 OSM，未使用随机或手绘占位建筑。高度只有 5 个体块有显式 `height`，其余 145 个优先按 `building:levels × 3.3 m`，再按建筑类型估算。每个建筑的 `estimated` 和 `height_source` 记录了这一过程。不能用于建筑日照、消防、排水或施工精度分析。

能源模块与温室、生活热水预热节点及线路属于课程方案设计，未被加入本文件的现状空间几何。不存在真实校园管网的含义。

## 复现

安装 `osmium` Python 包后，在项目根目录执行：

```sh
python scripts/extract-campus.py /path/to/shanghai-261117.osm.pbf
```

转换脚本保留建筑多边形及内环、按边界框裁剪道路点列，并增加示意高度字段；名称和几何无人工修订。完整参数和数据统计也见 `sources.json`。
