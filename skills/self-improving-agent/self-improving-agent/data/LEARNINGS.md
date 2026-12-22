# Learnings

## 2026-12-02 · 用户长期偏好：执行前必须报备并获同意

**规则（长期有效）**：任何改变系统状态的动作（写/改/删/移文件、junction、符号链接、
安装卸载、注册表/服务/计划任务/环境变量、进程启停）执行前，必须先向用户报备
（做什么/为什么/影响范围/回滚方式），得到明确同意后才执行。
只读勘察与分析不受限制，可直接执行。
不可逆动作（删除数据、清理备份）需在整体批准之外再单独确认一次。

**落地位置**：`$DSH_HOME/AGENTS.md`（DSH 自动作为用户全局指令加载，所有新会话生效）。
本条仅为备份副本。

**称呼约定**：用户称呼为「主人」，每次回应开头称呼一次。

---

## 2026-12-02 · Windows 下把 DSH 从 C 盘迁到 D 盘的可行方案

**结论**：可行。用「复制到 D 盘 → 校验 → 原件改名 → 原位建 NTFS junction」，
所有写死 C 盘绝对路径的配置（pnpm `.modules.yaml` 的 storeDir/virtualStoreDir、
`dsh-purge/desktop-install.txt`、快捷方式 TargetPath）**无需修改**即可继续工作，
因为 junction 对上层表现为原路径。

**关键事实**：
- DSH_HOME = `C:\Users\Administrator\.dsh`（由 `dsh-home-paths` 解析：
  显式配置 > `$DSH_HOME` > `~/.dsh`；进程环境里已注入 `DSH_HOME`，
  但 HKCU/HKLM 用户级环境变量里**没有**持久化该项 → 持久化写入用户级是安全的）
- Electron userData = `%APPDATA%\@deepseek-ai\dsh-desktop`（含 Cache / Code Cache / GPUCache）
- updater = `%LOCALAPPDATA%\@deepseek-aidsh-desktop-updater`
- pnpm store = `%LOCALAPPDATA%\pnpm\store\v11`；`.dsh\profiles\desktop\node_modules`
  与 store 之间是**硬链接**，跨卷复制会断链（pnpm 可自愈重链，但会占额外空间）
- `.dsh` 内有 4 个 junction/symlink：`dsh-add-skills`→`D:\dsh-add-skills`、
  `dsh-purge`→`D:\dsh-purge-1.1.71c`、`dsh-session-delete`→`D:\dsh-session-delete`、
  `profiles\mobile\node_modules`→`profiles\desktop\node_modules`（相对目标，跨卷后需重建）
- install 目录内有 1 个 junction：`resources\app\runtime`→`resources\runtime`
- robocopy 必须带 `/XJ` 跳过 junction，否则会跟随 D 盘插件链接把内容重复拉进来

**踩坑（重要）**：
1. **Windows PowerShell 5.1 按 GBK 解析无 BOM 的 UTF-8 .ps1** → 含中文的脚本直接报
   语法错误（"意外的标记"/"字符串缺少终止符"）。**写入 .ps1 后必须补 UTF-8 BOM**：
   `[IO.File]::WriteAllText($f, $text, [Text.UTF8Encoding]::new($true))`
2. **删除 junction 不能用 `Remove-Item`** → PowerShell 会进入交互确认
   （非交互模式报 "Windows PowerShell 处于非交互模式"）且有误删目标内容的风险。
   正确做法：`cmd /c rmdir "<path>"`，只删链接本身。
3. `New-Item -ItemType Junction` 在本机可用，但 `Remove-Item` 删 junction 会失败，
   所以统一用 `cmd /c rmdir`。
4. 建 junction 用 `cmd /c mklink /J`（需非交互可用的 cmd），比 `New-Item` 更可控。

**本机 C 盘空间真相**（2026-12-02 实测）：
- C: 150 GB / 剩 33.2 GB；D: 402 GB / 剩 352.9 GB；均为 NTFS
- DSH 相关占用仅约 **2.9 GB**（app 1.43 + .dsh 1.41 + userData 0.03 + updater 0.55）
- **真正的大头不在 DSH**：
  `AppData\Local\QNCEF1301Temp` 12.8 GB、`JianyingPro` 7.9 GB、`Doubao` 5.5 GB、
  `Roaming\抖店工作台` 4.3 GB、`Quark` 2.6 GB、`Program Files (x86)` 8.7 GB、
  `ProgramData` 6.7 GB、`Desktop` 7.4 GB、`AppData` 合计 49 GB
- 结论：搬 DSH 只能回收约 3 GB，真正解决 C 盘紧张要处理上面那几个大目录
