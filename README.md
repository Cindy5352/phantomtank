# QQ 幻影坦克生成器

一个支持控制台和 GUI 的幻影坦克生成器，输入两张图后输出一个可用于 QQ 的 `output.png`。

## 依赖

- Python 3.10+
- Pillow
- numpy
- tkinterdnd2
- PyInstaller（仅打包时需要）

## 安装

```bash
pip install -e .
```

## 控制台用法

```bash
phantomtank --cover cover.jpg --hidden hidden.jpg --out-dir out
```

支持输入：

- `.png`
- `.jpg`
- `.jpeg`

可选参数：

- `--size 1024x1024`
- `--fit cover|contain`
- `--mobile-black-light 0.12`
- `--mobile-black-color 0.60`
- `--white-light 1.25`
- `--white-color 0.60`

## GUI 启动

```bash
phantomtank --gui
```

或者：

```bash
phantomtank-gui
```

GUI 支持拖拽图片到输入框，也支持手动选择文件和输出文件夹。

## 打包

如果要生成不依赖 Python 的单文件 exe，先安装 `PyInstaller`，然后运行：

```powershell
pyinstaller --noconfirm --clean --onefile --windowed --name phantomtank --collect-all tkinterdnd2 phantom_tank.py
```

生成结果在 `dist\phantomtank.exe`。

## 灵感来源

- [幻影坦克架构指南（一）](https://zhuanlan.zhihu.com/p/31164700)

