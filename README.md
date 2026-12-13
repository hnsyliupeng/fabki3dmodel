# FabKit 3D 模型资产库（USD + GLB，按分类保存）

从 [FabKit 官方库](https://fabkit.dev/library) 下载的免费参数化工厂 3D 资产，分类保存到本仓库。

- **整机 179 台**：机器人与自动化、焊接、切割成形、机床、物料搬运、包装、计量检测、起重、装配工具、设施、仓储、增材制造、塑料铸造、安全、手工具
- **组件 270 个**：标准件 9 + 非标件 40 + 机加工零件 221（气动、电气、紧固件、夹具、视觉、驱动等）
- **格式**：OpenUSD（`.usda` + 纹理 + MDL，打包为 `_usd.zip`）、GLB（单文件 glTF，纹理内嵌）、FBX、SimReady 物理包（可选）、STEP（标准组件）
- **许可**：CC BY 4.0，商用/非商用均可，使用请注明 **FabKit**（https://fabkit.dev）。模型为仿真替身，非厂家 CAD。

> 上游总量约 **34.1 GB**（HuggingFace 数据集 `alaaeldakrory/fabkit`），单文件 0.4–20 MB。
> 本仓库 Git 只存目录 + 脚本 + 清单；二进制通过 **GitHub Release 按分类分包** 分发（见下文），避免仓库体积过大。

## 快速开始

### 1) 本地一键下载（USD + GLB，默认尺寸，全部整机）

```bash
git clone https://github.com/hnsyliupeng/fabki3dmodel.git
cd fabki3dmodel
bash scripts/download_fabkit.sh
# 或等价：
python3 scripts/download_fabkit.py --kind machines --formats usd,glb --sizes default
```

下载后结构（按分类）：

```
assets/
  automation/                  # 18 台
    cobot_6axis/
      cobot_6axis_default_usd.zip
      cobot_6axis_default.glb
  cutting-forming/             # 15 台
    press_brake/
      press_brake_default_usd.zip
      press_brake_default.glb
  ...（共 15 个整机分类）
  components/
    standard/  non-standard/  machine-parts/
  _download_report.json        # 本次下载报告（含 sha256）
```

### 2) 常用命令

```bash
# 只看目录，不下载
python3 scripts/download_fabkit.py --list

# 只下某个分类 / 某个资产
python3 scripts/download_fabkit.py --category automation --formats usd,glb --sizes default
python3 scripts/download_fabkit.py --asset press_brake --formats usd,glb,fbx,simready --sizes all

# 全部尺寸（small + default + large）
python3 scripts/download_fabkit.py --kind machines --formats usd,glb --sizes all

# 组件（STEP + USD + GLB）
python3 scripts/download_fabkit.py --kind components --formats step,usd,glb --sizes all

# 先看计划
python3 scripts/download_fabkit.py --kind machines --formats usd,glb --sizes default --dry-run
```

脚本只依赖 Python 3.9+ 标准库，支持断点续传 + sha256 校验（清单来自上游 `manifest.json`）。

### 3) 用 GitHub Actions 下载（无需本地网络）

合并本分支后，仓库 → **Actions → Download FabKit assets → Run workflow**，可选整机/组件/全部，
并填写分类/资产/格式/尺寸；跑完自动生成 **Release**（如 `fabkit-20261213`），每个分类一个 `.tar.gz`，直接下载解包即可。
注意：GitHub 只会显示默认分支上已启用的 workflow；本分支合并前，Actions 入口尚不可用。

## 分类一览（整机 179 台）

| 分类 | 目录 | 数量 | 说明 |
|---|---|---:|---|
| Automation | `assets/automation/` | 18 | 机器人、码垛、上下料、分拣 |
| Cutting & forming | `assets/cutting-forming/` | 15 | 激光、折弯、冲压、等离子 |
| Machine tools | `assets/machine-tools/` | 15 | CNC、车铣磨钻锯 |
| Material handling | `assets/material-handling/` | 33 | 输送机、AMR、缠绕、码垛 |
| Metrology | `assets/metrology/` | 18 | CMM、视觉检测、硬度、称重 |
| Packaging | `assets/packaging/` | 16 | 灌装、封口、贴标、装箱 |
| Welding | `assets/welding/` | 12 | 焊接机器人、焊机、变位机 |
| Lifting | `assets/lifting/` | 11 | 桥式/悬臂/龙门吊、升降台 |
| Assembly tools | `assets/assembly-tools/` | 13 | 拧紧、点胶、压装、手动工具 |
| Facility | `assets/facility/` | 7 | 烘箱、清洗、空压、配电 |
| Storage | `assets/storage/` | 6 | 货架、流利架、立库 |
| Additive | `assets/additive/` | 5 | FDM、WAAM、颗粒挤出 |
| Plastics & casting | `assets/plastics-casting/` | 4 | 注塑、压铸、吸塑 |
| Safety | `assets/safety/` | 3 | 焊接幕、安全柱、安灯塔 |
| Hand tools | `assets/hand-tools/` | 3 | 剪、压线、断线钳 |

完整清单：[`catalog/machines.json`](catalog/machines.json) / [`catalog/machines.csv`](catalog/machines.csv)；
组件清单：[`catalog/components.json`](catalog/components.json) / [`catalog/components.csv`](catalog/components.csv)。

每个分类目录下有 `README.md` 列出该分类全部资产及官网链接。

## 文件格式说明

| 文件 | 内容 |
|---|---|
| `<id>_<size>_usd.zip` | OpenUSD（`.usda`）+ 纹理 + MDL 材质 + 许可证 + 资产卡 |
| `<id>_<size>.glb` | 单文件 glTF，纹理内嵌（Three.js / Blender / Unity 直接用） |
| `<id>_<size>_fbx.zip` | FBX + 纹理 + 许可证 + 资产卡 |
| `<id>_default_simready.zip` | 默认尺寸物理包：刚体、碰撞体、关节、质量（Kit / PhysX） |
| `<id>_default_sim.glb` + `_sim.json` | 轻量仿真 GLB（约 45k 三角面）+ 连接点/传感器/PLC 信号 |
| 组件 `*.step` / `*.model.bin` | 标准件 STEP（mm）/ GLB |

尺寸：`small` / `default` / `large`（参数化生成，真实世界范围）；单位米，Z 向上。
其中 13 台为 **PLC-Ready**（带 PLC I/O 表、运动学、碰撞体、工作周期）。

## 目录结构

```
fabki3dmodel/
  README.md                  # 本文件
  NOTICE.md                  # 许可与署名
  catalog/                   # 机器可读目录（179 + 270）
    machines.json / .csv
    components.json / .csv
    categories.json
  scripts/
    download_fabkit.py       # 主下载器（USD/GLB 按分类）
    download_fabkit.sh       # 一键封装
    scrape_catalog.py        # 对比上游 ID，报告目录变更
  assets/                    # 下载落盘（按分类，见上表）
    <category>/<asset_id>/   # 每资产一目录
    components/{standard,non-standard,machine-parts}/
  .github/workflows/
    download-assets.yml      # 手动触发 → Release 分包
```

## 增量更新

上游每个资产有独立语义版本，`manifest.json` 记录每个文件的 sha256。
重跑下载脚本即可：未变化的文件自动跳过（校验通过），变化的才重下。

```bash
python3 scripts/download_fabkit.py --kind machines --formats usd,glb --sizes default
```

## 许可与署名

CC BY 4.0。来源：FabKit（https://fabkit.dev）· HuggingFace `alaaeldakrory/fabkit`。
使用时请注明 FabKit。详见 [NOTICE.md](NOTICE.md)。

## 备注

- 本仓库为上游资产的分类镜像/下载器，不修改原始文件。
- 如需把 GLB 直接进 Git（每个 0.4–2 MB），可启用 Git LFS（见 `.gitattributes`）后提交。
- 沙箱/CI 环境直连 HuggingFace 可能受限时，请用 Actions 工作流下载。
