# PoE2 AI Bridge · 让 AI 帮你比较两套配装

把一份 PoB2 导出码交给 AI，先让它说清装备和天赋，再用 Solved Exile 做同条件对照。支持标准 MCP 和命令行。个人制作的非官方工具，适配英文 Calcs 页面。示例用冰墙，换成你的主技能也可以做。

**想先看看效果？** 下载后双击 [开始这里.html](开始这里.html)，不用装任何东西就能看一次实跑记录。想自己跑，先试内置角色。这个包不含游戏客户端、PoB2 程序或任何真人角色。

## 三分钟上手

1. 安装 Python 3.12 和桌面 Chrome。Windows 解压到独立目录后双击 `setup.cmd`，或在目录中运行 `py -3.12 scripts/setup.py`。macOS / Linux 用 `python3 scripts/setup.py`。安装需要联网，脚本在包内创建 .venv，安装依赖并测试 MCP。没有 Chrome 可在服务环境中设置 SOLVED_EXILE_BROWSER=msedge，或用虚拟环境的 Python 执行 `-m playwright install chromium` 并设置 SOLVED_EXILE_BROWSER=chromium。
2. 看到 `Offline MCP OK` 后，把生成的 `mcp.local.json` 里 poe2-ai-bridge 这一项合并到客户端 mcpServers 下；支持 TOML 的客户端可复制终端打印的表。已有配置请保留。客户端能用 stdio 时优先用它，超时设为 300 秒。配置含本机路径，换目录要重跑，别把它转发。无需 API Key。
3. 重连 MCP，把下面这句话发给 AI。只想用命令行的读者可以跳到下一节。

> 先用 inspect_pob2 看 demo-rare，用 build_audit 比较 demo-rare 和 demo-cotb。如果有本地 pob2 就用 pob4agents_check 核对等级和装备件数。再调 local_compare，code 填 demo-rare，skill 填 Frost Wall，swap_ring 填 Ring 1。按普通段、闪电灌注段分开说平均击中、伤害类型、魔力和回复。没有实时结果就说失败，不要拿示例冒充实算。最后告诉我是否值得换、还缺哪条证据。

如果客户端只接受 Streamable HTTP，在本机用虚拟环境的 Python 运行 `scripts/server.py --http`，连接 `http://127.0.0.1:16221/mcp`。仅限本机，不开放公网，不提供普通 SSE 端点。关闭窗口即停止。

## 不用 MCP 也能跑

Windows PowerShell 在解压目录执行。其他平台把下文 .venv/Scripts/python.exe 换成 .venv/bin/python。

```powershell
# 离线读取内置角色，再看两套差在哪里
.venv/Scripts/python.exe scripts/cli.py inspect demo-rare
.venv/Scripts/python.exe scripts/cli.py audit demo-rare --second demo-cotb
# 读预先记录的面板，不启动浏览器
.venv/Scripts/python.exe scripts/cli.py example
# 实时运行官方网页，首次加载需要网络
.venv/Scripts/python.exe scripts/cli.py compare demo-rare --ring 1
# 用你自己保存的两份 XML 或纯文本导出码，技能用英文名
.venv/Scripts/python.exe scripts/cli.py compare A.xml --second B.xml --skill "Ice Nova"
```

导出码从 PoB2 的 Import/Export Build 复制完整字符串，或用保存的 XML。pobb.in 网页地址、角色名和图片不能直接当导出码。先在原工具导入再导出。通常不需要把 PoB2 开着。可选的 [pob4agents 接法与版本限制](POB2.md) 只用来独立核对结构，数值统一来自 [Solved Exile](https://app.solvedexile.com/poe2)。本地导出码不会自动更新，换装后重新导出。

## AI 实际调用什么

| 工具 | 输入与用途 |
|---|---|
| inspect_pob2 | 单份 code，列角色、戒指、技能组和宝石等级 |
| build_audit | code、可选 second_code，列武器组、槽位、珠宝、技能、树节点和部分条件差异。不能证明装备词缀合法 |
| pob4agents_check | 可选，本机 pob2 CLI 离线解析。没装可以跳过 |
| ring_variant | 在副本上将 Ring 1 或 Ring 2 换成示例转冰戒，返回 B 码 |
| gem_variant | 在副本上改宝石等级，group 和 gem 都从 1 开始。先看原组，手动核实宝石最低等级和装备要求 |
| local_compare | 单份或两份 code。second_code 和 swap_ring 二选一。固定相同主技能，details=true 可查原始面板节选 |
| frost_wall_example | 读内置历史数据，离线可用 |
| damage_budget | 用你给出的窗口时间、有效命中次数、平均击中和可选总耗蓝做算术，不预测触发次数 |

## 冰墙换戒指的实跑

70 级人工角色，17 级 Frost Wall，其他字段相同。[查看当次原始结果](examples/frost-wall.json)。

| 指标 | 稀有戒 | 意志呼唤 |
|---|---:|---:|
| 普通段平均击中 | 90.2 | 90.2 |
| 闪电灌注段平均击中 | 88.3 | 88.3 |
| 灌注段伤害类型 | 电 8–154 | 冰 8–154 |
| 魔力 | 704 | 651 |
| 每秒回蓝 | 42.2 | 33.9 |

这身为了提高单次命中不用换。要靠转冰改善冻结，下一步对比同一目标实际冻结次数和施法中断次数。输出变化可能来自冻结频率，即使平均击中完全一样。版本更新后以你复跑的结果为准。

## 什么时候要自己搭模拟

- 普通攻击、法术直击只改一个数值，命中次数和覆盖率没变，先看面板。比较攻速、施法速度还要看单位时间内有效次数。持续伤害看层数、刷新、持续时间和覆盖率；召唤看存活数量与出手时间。这个网页读取器只支持能找到平均击中的面板，不覆盖所有持续伤、召唤或多阶段技能。
- 触发、冷却、冻结、投射物重叠、走位和缺蓝会改变每秒有效次数。先录同一目标的固定时窗，再算。比如 `damage_budget(hits=[100,500], counts=[20,3], seconds=10, costs=[120,80])` 得到 350 每秒伤害、20 每秒耗蓝。这里的 20 次和 3 次是举例输入。
- 冰法实例见 [IceSim](https://github.com/liuzhanhao-923/poe2-icesim/tree/main/guide/v6)。解放只让已消耗异常生成对应基础，三份或四份冰霜基础一起参与转化和 Gain，最后再筛选输出。直接把 Solved Exile 最终冰伤乘三会连火转冰都多乘。该模型是单独的研究项目，这个 MCP 不会自动套用。
- 想做预算排序可参考 [Next Upgrade](https://github.com/liuzhanhao-923/poe2-next-upgrade)。先排除缺属性、精魂、技能栏、抗性、词缀冲突的组合；再用同区服同赛季可比挂单的中位数估价。工具不查实时市集，不代买。

## 隐私与排错

- MCP 只吃构筑码或 XML，AI 客户端能看到你给它的内容，包括变体码里保留的原始字段。敏感档案优先本地用 CLI，仅把摘要提供给 AI。不要分享自己的 mcp.local.json、.venv、日志、账号、备注或原始导出。
- 实时读取需要用人工示例在线加载官方网页，然后在新的临时浏览器上下文阻断网络，才导入实际构筑；不读取已登录浏览器，不自动发布，不在失败后改成在线导入。它依赖第三方网页代码，不能当作独立的离线安装包。需要完全断网时只用 inspect、audit、example。
- 用 `python scripts/check.py` 测 MCP，加 `--live` 测官网，加 `--pob` 测可选 CLI，均用包内虚拟环境的 Python。网页卡住先确认英文页面、Chrome 可启动、能加载公开资源。请单次运行，两次间隔至少 6 秒。
- 选错技能或同名组冲突时，先在副本中仅保留一个目标主技能组。冰墙会分普通和闪电灌注，其他技能只读所选阶段。触发组里的子法术和自定义配置需在原工具核对，读不到就停，别用侧栏总秒伤代替。
- 这是第三方参考实现，页面改版可能需要调整 scripts/engine.py 和 scripts/isolated.py。已在 Windows、Python 3.12 和 Chrome 实测，其他平台未实测。
