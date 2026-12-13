# FrostLine 飞行模型

八份源文件使用 Blender 5.2 制作，已内嵌贴图。打开文件后切到「材质预览」可查看涂装。下表中的渲染图由 Blender Cycles 重新载入导出的 GLB 后生成，游戏内的环境光、阴影和距离会改变实际观感。

| 模型 | 可编辑的 Blender 文件 | 渲染图 | 在游戏中查看 |
| --- | --- | --- | --- |
| F/A-18C | [F-A-18C-flight.blend](models/f18-source/F-A-18C-flight.blend) | [单座舱与机翼](three-views/flight/fa18c.png) | 机库和出击 |
| 歼-16 | [J-16.blend](models/j16-source/J-16.blend) | [串列双座与机尾](three-views/flight/j16.png) | 机库和出击 |
| 歼-20 | [J-20.blend](models/j20-source/J-20.blend) | [鸭翼与三角翼](three-views/flight/j20.png) | 机库和出击 |
| 歼-35 | [J-35.blend](models/j35-source/J-35.blend) | [舰载型外观](three-views/flight/j35.png) | 机库和出击 |
| F-35A 闪电 II | [F-35A.blend](models/f35-source/F-35A.blend) | [单发与舱盖](three-views/flight/f35.png) | 机库和出击 |
| F-22A 猛禽 | [F-22A.blend](models/f22-source/F-22A.blend) | [菱形翼与扁平机尾](three-views/flight/f22.png) | 机库和出击 |
| K-7 游隼 | [K-7.blend](models/k7-source/K-7.blend) | [机身与双垂尾](three-views/flight/k7.png) | 编队与对手 |
| 11 款导弹外观 | [Missiles.blend](models/missiles-source/Missiles.blend) | [全部展示版](three-views/flight/props.png) | 局内飞行物 |

## 外形与来源

- F/A-18C 以项目保存的 `F-A-18C-rebuilt-v2.blend` 为基础，来源为 [FGMEMBERS/F-18C](https://github.com/FGMEMBERS/F-18C)。本次增加座舱内饰、飞行员、翼面分缝及尾部金属表面，原始底模另存保留。
- 歼-16 沿用 FGUK / [FGMEMBERS/SU-27](https://github.com/FGMEMBERS/SU-27) 衍生底模，细化座舱后方过渡、两名乘员与机身表面。机体涂装和法线贴图独立。进气道和机翼等局部仍沿用原网格，舷号为示意。详见[修改记录](models/j16-source/CHANGES.txt)。
- 上述两架飞机的衍生模型均沿用 [GPL-2.0](models/j16-source/COPYING)。座舱内部、面板接缝和材质按可见外观做了近似处理，精度限于游戏画面。
- 歼-20、歼-35、F-35A 和 F-22A 为本项目在 Blender 中新建的外观模型，使用独立轮廓与材质参数。舷号、座舱、涂装、接缝和局部曲面为游戏美术近似。歼-35 采用舰载型外观，沿用空中出击流程。
- 歼-16 的原贴图共用左右下翼面的坐标。重绘时清除旧图案，由 `scripts/roundels.py` 将八一军徽分别投到双垂尾及上下翼面，横条随弧面分段。歼-20、歼-35 同样使用可编辑的独立军徽。见[垂尾左侧](three-views/flight/bayi-left.png)和[垂尾右侧](three-views/flight/bayi-right.png)。
- K-7 是项目虚构机型。此次重新建模，编队共享机体网格，各自控制标记和尾焰。
- 11 款导弹沿用项目原有外形比例，更新了表面曲线、边缘倒角和涂装。标记为美术设计。游戏版合并为 `missiles-game.glb`，共 7,114 个三角形。展示版保留更多细节。

机库中放下起落架并隐藏乘员，出击时切换。游戏延续 1.22 的无外挂外观，源文件保留的部分旧附件在运行时隐藏。已有机型参数与经济系统沿用原设定。四架新机各有独立基础值。

## 复现和验证

本次使用 Blender 的 Python 模块 `bpy==5.2.5` 和 NumPy。也可在完整仓库根目录通过 Blender 5.2 后台运行。前五个脚本重新生成对应的源文件与 GLB，会覆盖同名输出。手工编辑过的源文件请先另存。

```sh
for script in export-fa18 build-j16 build-fighters build-k7 build-missiles render-flight-models
do
  blender --background --factory-startup --python-exit-code 1 --python "scripts/$script.py" || exit 1
done
HANGAR_CARDS=1 SAMPLES=7 blender --background --factory-startup --python-exit-code 1 --python scripts/render-flight-models.py
```

歼-16 灰色底图已经保存。仅在需要重制该底图时，用安装有 NumPy、SciPy 和 Pillow 的 Python 运行 `python3 scripts/j16-livery.py`，再运行 `build-j16.py`。

仅查看已导出模型的渲染效果时，可只运行 `scripts/render-flight-models.py`。图片写入 `verification/flight-models/`，不会自动替换此文档的示例图。指定 `HANGAR_CARDS=1` 时，导出六张透明选机缩略图至 `assets/hangar/`。

运行 `npm test` 检查网格、贴图、源文件哈希和资源释放。在已安装 Playwright 与 Chromium 的环境，启动 `python3 server.py --port 8778 --no-open` 后运行 `npm run test:models`。该测试在机库与战役中检查六款可驾驶机型、三架僚机以及 11 款道具的贴图，并在相同目录中保存游戏截图。
