# 照片批量整理与重命名工具

一个用于整理钻孔、施工记录等工程照片的 Windows 桌面工具。把照片拖到对应编号的方框，确认文件名和保存方式，就可以批量导出。

![主界面：按钻孔编号分配照片，预览保存文件名](docs/assets/main-window.png)

## 快速开始

1. 运行构建后的 `PhotoBatchRenamer.exe`。
2. 输入工程名称、钻孔前缀和编号范围。工程名称留空时使用 `xxx工程项目`，钻孔前缀默认为 `ZK`，编号范围默认为 1–12。
3. 把 JPG、JPEG 或 PNG 照片拖到对应方框。多张照片会从落点起依次填入后续可用方框。
4. 检查方框下方的文件名，需要时直接编辑。例如，工程名称为「示例工程」，编号为 `BK3`，原图为 `IMG_003.JPG`，默认保存名就是 `示例工程 BK3.JPG`。
5. 选择保存方式和目标文件夹，点击「保存并重命名」。首次使用可先用复制模式核对结果。

## 预览与整理

点击缩略图可以查看大图。鼠标移到照片上会显示翻页箭头，也可以用键盘左右键切换。预览窗口和主界面共享同一个保存文件名。

![照片预览：大图、保存文件名和当前张数](docs/assets/photo-preview.png)

关闭程序时会记录当前任务。重新打开后，如果原照片路径失效，对应方框会显示「原文件不存在」。卡片上的 `×` 和「一键清空」只清除任务中的照片引用。

## 保存方式

| 方式 | 结果 |
| --- | --- |
| 复制到指定目录 | 按目标名称生成副本，保留原文件 |
| 移动到指定目录 | 按目标名称移动照片，成功后原路径中的照片不再保留 |
| 原目录直接重命名 | 在各自原目录改名，分两个阶段处理文件名互换及循环重命名 |

保存前会检查源文件、空方框和目标同名冲突。确认后才跳过空方框或覆盖同名文件。原目录重命名遇到异常时会尝试回滚，重要照片请先备份。

## 从源码运行

环境为 Windows 10 或 11，Python 3.11 及以上。以下命令在项目根目录的 PowerShell 中运行。

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe app.py
```

运行自动化测试：

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

构建 Windows 单文件程序：

```powershell
.\build.bat
```

输出文件为 `dist/PhotoBatchRenamer.exe`。可执行程序以窗口模式启动，无需单独安装 Python。

## 文档

- [使用说明书](docs/使用说明书.md)
- [开发日志](docs/开发日志.md)
- [Windows 手工验证清单](tests/manual_checklist.md)
