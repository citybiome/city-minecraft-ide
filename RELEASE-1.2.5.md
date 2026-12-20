## City Minecraft Java IDE v1.2.5 · 镜像下载 & 加载器修复

有用户反馈：装带加载器的 Minecraft 一直转圈，几年都下不完；而且下载太慢。

### 修复
- **镜像优先**：版本清单、版本 json、客户端 jar、库文件、资源索引、资源文件、加载器配置、安装器、加载器依赖，全部优先走 BMCLAPI 国内镜像，失败自动回退官方源
- **加载器自动安装**：装 Fabric / Forge / NeoForge / Quilt 时会自动先下载基础原版，再下载并运行对应的安装器，装完版本列表里能直接看到
- **不再卡死**：安装出错会复位进度条并把原因显示出来，不会再一直显示「下载中」或「已有任务在进行」
- **启动修复**：加载器版本的父子参数、classpath 会自动合并；Forge 启动自动带 `--launchTarget`；Fabric 的依赖库按 Maven 坐标正确进 classpath；加载器版本会出现在版本列表里
- **更快**：扫描本地 Java 改为读 JDK 自带 release 文件，启动秒出列表

### 安装
下载 `CityMinecraft-IDE-1.2.5-Setup.exe`，双击安装，不需要管理员权限。

