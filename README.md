<p align="center"><img src="assets/taionis-logo.png" alt="Taionis 太元" width="100"></p>
<h1 align="center">Taionis Figure · 太元科研绘图</h1>
<p align="center"><b>从参考图学习绘图风格，用你提供的数据生成可复现的科研图。</b></p>
<p align="center"><b>中文</b> · <a href="README.en.md">English</a></p>

![Taionis Figure · 本地复核示例](docs/review.png)

## 安装和调用

下载 [ZIP 压缩包](https://github.com/RongpengGong/Taionis-Figure/archive/refs/heads/main.zip) 并解压，或克隆本仓库。在项目目录打开终端，使用 Python 3.9 或更高版本。

| 系统 | 安装到 Codex |
|---|---|
| macOS | `python3 install.py` |
| Windows | `py -3 install.py` |

脚本为技能创建独立环境，可复用系统中已有的 Python 包，遇到同名安装目录会停止。安装到 Claude Code 或 DeepSeek Harness 时，在 install.py 后加 `claude` 或 `dsh`。安装完成后新开一个对话，附上材料即可使用。

> 用 $taionis-figure 参考附件的配色和坐标轴风格，用我的 Excel 表生成两个面板。误差线取表里的标准误列，交付 PDF、SVG、PNG 和复现脚本。

## 使用说明

参考图片或 PDF 提供颜色、宽高比和坐标轴线索。智能体核对图例次序、图表类型与布局，脚本只从 CSV、TSV 或 XLSX 读取观测值。测得的配色可能含抗锯齿中间色，栅格图中的字体和字号为估计值。

| 功能 | 说明 |
|---|---|
| 科研图 | 折线图、散点图、分组柱形图、箱线图、直方图、热图，最多 16 个面板 |
| 数据核对 | 核对原表、选用列和文件指纹。缺失值、Excel 公式或负误差幅度需要先处理 |
| 图形导出 | PDF、保留文字的 SVG、PNG。热图的颜色矩阵使用图像对象 |
| 复现材料 | Python 脚本、选用列的数据快照、绘图方案、依赖版本和核对报告 |

示例使用模拟温度与标准误，参考图和输出图来自不同数据。误差幅度直接取自给定列。参考图不会被用来推算观测值。复现包包含选用的数据列，分享前请检查隐私和数据授权。

## 试跑示例

在源码目录使用当前 Python 环境运行。Windows 可将 `python3` 换为 `py -3`。重复执行时请更换输出目录。

```bash
python3 -m pip install -r requirements.txt
python3 run.py doctor
python3 run.py extract --input examples/reference.png --session demo/scan
python3 run.py inspect --data examples/data.csv
python3 run.py build --profile demo/scan/profile.json --plan examples/plan.json --data examples/data.csv --out demo/result
python3 run.py check --out demo/result --data examples/data.csv
python3 demo/result/reproduce.py demo/reproduced
python3 tests/test_figure.py
```

结果位于 `demo/result/figure.pdf`。打开同目录的 `review.html` 可对照和回放。给 build 命令加 `--live` 可以在独立的本地浏览器页面查看进度。脚本无需额外 API 密钥。复核报告可能含原始内容，请留意智能体的数据设置及分享范围。

已在 macOS 本地试跑。提供 Windows 安装与执行支持，尚未在 Windows 真机验证。

[技能工作流](SKILL.md) · [参数说明](references/plot.md)

[Taionis Word](https://github.com/RongpengGong/Taionis-Word) · [Taionis image AI](https://github.com/RongpengGong/Taionis-image-AI) · [Taionis image PPT](https://github.com/RongpengGong/Taionis-image-PPT) · [Taionis image Excel](https://github.com/RongpengGong/Taionis-image-Excel) · [Taionis PPT](https://github.com/RongpengGong/Taionis-PPT)
