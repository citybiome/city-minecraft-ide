## City Minecraft Java IDE v1.2.2 · 修复卸载

修了一个一直藏在安装包里的问题：**卸载**。

### 修复
- 双击安装目录里的 `Uninstall.exe` 现在直接进入卸载窗口（以前没带 `--uninstall` 参数，会再弹一次安装向导，看起来就像「没有卸载」）
- 开始菜单里那个「卸载」快捷方式也补上了 `--uninstall` 参数
- 卸载时会先结束安装目录里正在运行的 `CityIDE.exe` 和 Python 后端，再删目录 —— 以前启动器开着的时候点卸载，文件会被占用删不掉
- 卸载完顺手清掉桌面 / 开始菜单快捷方式和 Windows 注册表里的卸载项

### 新增
- 启动器「设置」里新增 **卸载本程序** 按钮；便携版（没有 `Uninstall.exe`）会提示直接删除程序目录

### 怎么卸载
- 开始菜单 → `City Minecraft Java IDE` → **卸载**
- 或者 Windows「设置 → 应用 → City Minecraft Java IDE → 卸载」
- 或者启动器「设置 → 卸载本程序」

只删程序文件和快捷方式，`.minecraft` 里的存档、模组、日志都不会动。

### 安装

下载 `CityMinecraft-IDE-1.2.2-Setup.exe`，双击，选目录，装完就跑。
不需要管理员权限，不需要另装 Python / WebView2，自带运行时。

官网宣传页：https://city-minecraft-ide.netlify.app/
