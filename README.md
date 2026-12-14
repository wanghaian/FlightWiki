# FlightWiki · 本地代码知识库

[English](README.en.md) · [MIT](LICENSE)

Browse one local source tree with file and line references, symbol search and stale-page detection.

想知道一个函数在哪里定义、文档又是怎样描述它的？选一个本地目录，生成导览，再按符号或中英文关键词查看引用。默认离线运行，无需账号、数据库服务或模型。

![在随附的库存示例中搜索 available_items，可以对照 README 和 Python 函数定义。](docs/preview.png)

_在随附的库存示例中搜索 available_items，可以对照 README 和 Python 函数定义。_

## 快速体验

使用 Python 3.12，在项目根目录执行。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py demo
```

打开 http://127.0.0.1:8765 ，点击“生成 Wiki”。展开引用，查询 `available_items`。改动副本里的 demo/catalog.py 并刷新，可看到文档过期提示。

## 用自己的源码

停止当前服务后运行 `python run.py 目录路径`。一次只处理启动时指定的单个项目，网页不能另选路径。该本地服务不做用户登录，只应在可信的单用户设备上运行。不要使用内网穿透、端口转发或公网代理。

- 启动时不会读取托管平台账号、拉取远程仓库或自动枚举其他项目。索引会递归读取选中目录，跳过含有 `.git` 文件或目录的嵌套仓库。没有 Git 标记的普通源码副本仍在读取范围内，请直接选具体项目目录，避免选择多个项目的共同父目录。
- 离线导览最多 6 页，每页最多 6 个文件，每个文件最多取前 200 行与约 6000 字符。关键词查询检索全部入选文本，最多返回 12 条代码位置。
- 限制为 5000 个候选文件和 64 MB，总览会跳过大于 1 MB 的单文件、隐藏目录、常见凭据文件、符号链接和部分构建目录。过滤规则无法识别所有秘密，请只打开已获准阅读、确认过内容的项目。
- 默认缓存位于 .local，包含代码片段和文档。可用 --cache 指定私有缓存目录。请勿分享缓存。
- 可选参数 --model 模型名 仅连接 127.0.0.1:11434 的兼容模型服务，模型会接收源文件名、README、查询及代码片段。请自行确认该服务的数据处理范围。离线索引仅作文件与符号导航。

## 测试与来源

运行 `python -m pip install pytest` 和 `python -m pytest -q`。项目基于 [DeepWiki-Open](https://github.com/AsyncFuncAI/deepwiki-open) 的文档结构解析、提示词等代码，保留原 MIT 许可与版权声明。此版本使用独立本地入口、存储和界面。

## 许可

本项目采用 [MIT 许可证](LICENSE)。分发时请保留版权和许可声明。
