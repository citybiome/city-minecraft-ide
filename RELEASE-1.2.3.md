## City Minecraft Java IDE v1.2.3 · WebView2 兼容修复

有朋友反馈：别的电脑上打开启动器，弹出「界面初始化失败：灾难性故障（异常来自 HRESULT:0x8000FFFF）」。
原因是这台电脑的 WebView2 运行时缺失/损坏，或者系统是 32 位的；以前程序只会弹一个错误框。

### 修复
- 启动器会自动换数据目录重试（程序目录 → `%LOCALAPPDATA%`），装在 `Program Files` 也能正常初始化
- 本来就没装 WebView2 运行时的电脑：弹窗点「是」，自动下载微软官方引导程序并静默安装，装完自动重试
- 32 位 Windows / 装不上运行时 / 其他初始化失败的电脑：自动改用系统默认浏览器打开启动器界面，功能照常可用，不会再打不开
- 错误提示更清楚，说明发生了什么、下一步怎么做

### 安装
下载 `CityMinecraft-IDE-1.2.3-Setup.exe`，双击，选目录，装完就跑。
不需要管理员权限，不需要另装 Python。

官网宣传页：https://city-minecraft-ide.netlify.app/
