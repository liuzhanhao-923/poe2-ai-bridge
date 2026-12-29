# 用 pob4agents 多核对一次导入结果

**先用内置的 `build_audit` 看装备和技能，再让 Solved Exile 算伤害就够了。** 如果想知道另一个本地导入器能否认出同一份构筑，再装这个可选工具。它不需要启动桌面版 Path of Building 2。

这三个名字容易混淆。

| 名称 | 在这个包里的用途 |
|---|---|
| 桌面版 Path of Building 2 | 可以从这里导出 PoB2 构筑码或 XML，也可以用它人工打开构筑核对 |
| [pob4agents](https://github.com/Path-of-Agents/pob4agents/tree/main/poe2) 的 `pob2` 命令 | 用独立的导入器检查等级、职业、主技能组编号、分配的节点数、已装备物品数和技能组数 |
| [Solved Exile](https://app.solvedexile.com/poe2) | 用 `local_compare` 对同一个技能的同一段做面板对照 |

## 在 Windows 上试一次

1. 先按本包 README 建好 Python 环境。从 [pob4agents 发布页](https://github.com/Path-of-Agents/pob4agents/releases) 选 **poe2** 版本，下载适合你系统的压缩包，解压后找到 `pob2.exe`。不要选 PoE1 版，也不要把路径指向桌面模拟器。
2. 如果命令已经在 PATH，直接运行下方最后一行。否则在本包目录打开 PowerShell，把第一行换成自己信任的可执行文件路径。

```powershell
$env:POB2_CLI = 'D:\Tools\pob4agents\pob2.exe'
& $env:POB2_CLI --version
& .\.venv\Scripts\python.exe scripts/cli.py pob demo-rare
```

3. 在 MCP 客户端里用时，把同一绝对路径写进该服务的 `env.POB2_CLI`，保留原有的其他配置，重启 MCP 服务。PowerShell 里的环境变量只影响这个窗口和它启动的程序。

其他系统可使用 PATH 中的 `pob2` 或指定本机可执行文件绝对路径。源码开发者也可以把 `POB2_CLI` 指向编译后的 `poe2/apps/cli/dist/src/cli/index.js`，并确保 PATH 中有适配的 Node.js。本包不会替你下载或运行安装脚本。

## 一句话给 AI

> 先用 pob4agents_check 分别检查 demo-rare 和 demo-cotb，再用 build_audit 比较两份构筑，说明改了哪个部位。确认两份都是 70 级风暴编织者、4 个天赋节点、5 件装备、1 组技能，再用 local_compare 比较 Frost Wall 的普通段和闪电灌注段。把伤害类型和平均击中分开说。如果 CLI 不可用，直接说明跳过了第二个导入器。

两个示例的摘要应该相同。换一枚戒指不会改变已装备物品的数量。摘要一致只说明基本结构相符，不能据此断言装备合法、词缀都生效或游戏中触发次数相同。真实角色的“已分配节点数”也不等于消耗的普通天赋点数。

## 离线边界和验证版本

适配器把经过桥接程序清理的 XML 重新压成 PoB2 码，用标准输入传给本机 `pob2 import - --offline --format summary --json`。它使用临时运行目录，不传链接，不调用 `--load`、引擎守护进程或市场查询，也不返回原始日志和备注。它依赖本机 CLI 遵守离线选项，没有对第三方程序施加网络沙箱。只运行可信来源的程序。把私人构筑码直接粘到云端 AI 对话仍会把构筑发给该服务。

本机实跑使用 Windows、Node.js 26.15.0 和从源码编译的 pob2 0.2.24。另核对了 [poe2-v0.3.1 的导入命令源码](https://github.com/Path-of-Agents/pob4agents/blob/poe2-v0.3.1/poe2/apps/cli/src/cli/commands/builds/import_cmd.ts)，没有实跑该版本发行包。如果提示版本或格式错误，可先运行 `pob2 import --help --offline` 检查是否支持摘要输出。这个检查不会调用 pob4agents 的解放求解器，也不会重新计算 XML 中缓存的 DPS。
