# PoE2 AI Bridge · 给 AI 接上 Solved Exile

让 AI 把几种换装和天赋方案放在一起，用 Solved Exile 算清楚伤害、生存和魔力续航各差多少。比如换上转冰戒，冰墙平均击中没变，伤害类型变了，每秒回蓝还少了 8.3。

**不用安装或打开桌面版 PoB2。** 在 [Solved Exile](https://app.solvedexile.com/poe2) 打开构筑，点 **Share → Copy build code**，或直接给 AI 一个公开的 `https://pobb.in/构筑ID` 链接。面板数值来自 Solved Exile 的英文 Calcs。PoB2 是这里通用的构筑格式，另装 pob4agents 只用于可选的结构核对。支持标准 MCP 和命令行，非官方项目。

**想先看看效果？** 下载后双击 [开始这里.html](开始这里.html)，不用装任何东西就能看一次实跑记录。想自己跑，先试内置角色。这个包不含游戏客户端、PoB2 程序或任何真人角色。

## 哪些输入能用

| 手里有什么 | 怎么给 AI | 能做什么 |
|---|---|---|
| Solved Exile 当前构筑 | Share → Copy build code，或 More export options → Download .xml | 读结构、对照差异、读实时面板。两种都用自带冰墙角色做过导出回读 |
| 公开 pobb.in 链接 | 直接给 `https://pobb.in/ID` 或末尾加 `/raw`，去掉查询参数 | 下载完整构筑后按同样流程处理，测试了三份公开 PoE2 构筑 |
| 兼容的 PoB2 完整码或 XML | 把码交给 MCP，或者在本机用 CLI 读文件 | 根节点要是 PathOfBuilding2，含 Build。桌面版也能用作导出来源 |
| 游戏内规划器 | Solved Exile 的 Download .build 或 Copy file contents | 仅 inspect，列升华、天赋和武器组编号、技能及装备文本。不能凭这些字段还原完整面板 |
| Solved Exile 分享网址 | 优先打开后复制构筑码 | 实验性读取公开页面内嵌的完整码，只有摘要时停止。只用模拟页面做了测试，不能保证网址都能读 |
| poe.ninja 角色页 | 若页面提供兼容的完整 PoB2 码，可复制后再试 | 暂不直读角色网址，未用真人天梯档做来源验证 |

不要把角色名、截图、游戏内规划器 JSON 或分享页的摘要当作完整构筑。换装后要重新导出。详见 [Solved Exile 的分享说明](https://app.solvedexile.com/manual/sharing)。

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
# 实时运行官方网页，每次启动要联网预加载
.venv/Scripts/python.exe scripts/cli.py compare demo-rare --ring 1
# 用你自己保存的两份 XML 或纯文本导出码，技能用英文名
.venv/Scripts/python.exe scripts/cli.py compare A.xml --second B.xml --skill "Ice Nova"
# 一次加载，依次读原档和三份副本
.venv/Scripts/python.exe scripts/cli.py compare A.xml --second B.xml --second C.xml --second D.xml --skill "Ice Nova" --details
```

把下面命令中的 ID 换成你要读的公开构筑编号。CLI 在本机读取文件路径或明确写在参数里的网址，MCP 接收构筑内容或网址，不读取你机器上的任意路径。

```powershell
.venv/Scripts/python.exe scripts/cli.py inspect "https://pobb.in/ID"
.venv/Scripts/python.exe scripts/cli.py audit A.xml --second "https://pobb.in/ID"
.venv/Scripts/python.exe scripts/cli.py compare A.xml --second "https://pobb.in/ID" --skill "Ice Nova"
.venv/Scripts/python.exe scripts/cli.py inspect "角色.build"
```

**可以直接发给 AI**

> 用 poe2-ai-bridge 检查我给的这两份构筑。先用 build_audit 核对武器组、技能和战斗条件，列出会影响比较的差异，再用 local_compare 读同一主技能的面板。检查耗蓝、回复和伤害类型。条件不一致就说清原因，别直接比较总秒伤。只读我明确提供的链接，别上传角色或发布分享。

看差异不要求浏览器。实时读数会启动独立的无界面浏览器，固定主技能，不自动替你调平两个角色的条件。触发频率、重叠和实战覆盖需要另算。可选的 [pob4agents 接法与版本限制](POB2.md) 不影响以上功能。

## AI 实际调用什么

| 工具 | 输入与用途 |
|---|---|
| inspect_pob2 | 单份完整输入列角色、戒指、技能组和宝石等级，规划器 JSON 只列结构 |
| build_audit | code、可选 second_code，列武器组、槽位、珠宝、技能、树节点和部分条件差异。不能证明装备词缀合法 |
| pob4agents_check | 可选，本机 pob2 CLI 离线解析。没装可以跳过 |
| ring_variant | 在副本上将 Ring 1 或 Ring 2 换成示例转冰戒，返回 B 码 |
| gem_variant | 在副本上改宝石等级，group 和 gem 都从 1 开始。先看原组，手动核实宝石最低等级和装备要求 |
| local_compare | 1～8 份，按 code、可选 second_code、extra_codes 数组的顺序返回。swap_ring 仅用于单份输入。details=true 返回各段完整 Calcs 文本和摘要 |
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

## 让 AI 帮你试几种改法

能读写文件的 AI 可以直接改 XML 副本里的词缀、辅助、珠宝，再重算。比如把下面这段连同自己的 XML 给 AI。

> 保留原档 A。分别从 A 复制三份，B 只改一条戒指上的冰冷抗性，C 只关闭冰环的一颗伤害辅助，D 只卸下一颗稀有珠宝。先逐份用 build_audit 和 A 核对改动，再用 local_compare 一次跑完四份，技能选 Ice Nova。按普通和冰灌注分开对比平均击中、冻结时间和每秒耗蓝，同时列出冰抗、护盾和冰冷一击线。缺项不要按零算。

MCP 调用示意为 `local_compare(code=A, second_code=B, extra_codes=[C,D], skill="Ice Nova", details=True)`，这里的 A 到 D 是完整 XML 字符串。CLI 才直接接收本地文件路径。**工具不检查词缀是否合法**，还得核对词缀来源、互斥组、前后缀数量、属性需求和保留资源。不要改 XML 里的旧面板数字充当结果。

摘要按页面实际提供的项目返回。看生存时把有效生命池（Effective Hit Pool）、五类最大可承受一击（Maximum Hit Taken）和持续伤害承受池（Effective DoT Pool）分开读。持续伤害承受池不能当成每秒回复。比较前核对敌人和战斗条件，缺失的数值可在 `details=true` 的 `calcs` 全文查找。

也实测过修改 XML 副本当前天赋树的 `Tree/Spec@nodes`。在内置 70 级示例移除 39640 重新导入，普通冰墙的感电几率从显示 0% 变为不显示，两段平均击中仍是 90.2 和 88.3。这个例子只验证能重新读取，不能证明改点必定有效。要另外核对天赋路径、点数、升华及两组武器专精。

## 怎样查触发组里的法术

把 `skill` 填成法术的英文全名。用公开的 95 级冰法档实测，异常状态释放组里的彗星（`Comet`）、活动炸弹（`Living Bomb`）和霜焰组里的元素解放（`Elemental Discharge`）都能单独读取。每批比较一个技能，换技能另跑一批。目标要已启用、名称唯一，且能在 Calcs 下拉框选到并显示平均击中。页面上的触发频率和单技能秒伤不等于整套构筑的实战秒伤。

## 攻击、法术和持续伤害怎么看

Calcs 有阶段选择时，工具逐段返回。闪电箭分 Projectile 和 Beam，碎骨分 Initial Strike 和 Shockwave。使用同一段对照，能否打到同一目标要另查。

- 攻击看 MH / OH Average Hit（主手和副手命中时的平均伤害）、Chance to Hit（命中率）和 Att. per second（每秒攻击次数）。Average Damage 已考虑命中率。例如人工闪电箭的主手平均击中 3.5，命中率 82%，面板每次出手平均伤害 2.9。不能再乘一次命中率，也别直接把双手数字相加。
- 法术击中读 Skill Average Hit。纯持续伤害读 Skill DoT DPS，传染示例为 60.1。Effective DoT Pool 是防御项。缺失字段不填零。
- 火球测过 Projectile、Explosion 和 Firebolts 三段。Essence Drain 的 Projectile 要看平均击中，Damage over Time 要看持续伤害，后者显示的零击中不能代替持续伤害。
- 召唤仅为有限验证。输入 Raise Zombie 或 Skeletal Arsonist，切到 Minion，只读当前选中的召唤物动作，实测分别是 Basic Attack 和 Fire Bomb。核对返回的 actor、minion_skill。这里的防御属于召唤物，resources 留空，不能拿来评价玩家生存。不自动轮换所有动作，不推算整群召唤物的实战输出。
- 在项目目录运行 `.venv/Scripts/python.exe scripts/combat_samples.py bow --check`。可将 bow 换成 melee、dual、spell、dot，分别验证单锤、双持、冰墙、传染。人工样本只用于检查读数，不能当作角色配装建议。

## 什么时候要自己搭模拟

- 普通攻击、法术直击只改一个数值，命中次数和覆盖率没变，先看面板。比较攻速、施法速度还要看单位时间内有效次数。持续伤害看层数、刷新、持续时间和覆盖率。召唤看存活数量与出手时间。网页需显示可识别的平均击中或持续伤害数值，无法覆盖所有技能。
- 触发、冷却、冻结、投射物重叠、走位和缺蓝会改变每秒有效次数。先录同一目标的固定时窗，再算。比如 `damage_budget(hits=[100,500], counts=[20,3], seconds=10, costs=[120,80])` 得到 350 每秒伤害、20 每秒耗蓝。这里的 20 次和 3 次是举例输入。
- 冰法实例见 [IceSim](https://github.com/liuzhanhao-923/poe2-icesim/tree/main/guide/v6)。解放只让已消耗异常生成对应基础，三份或四份冰霜基础一起参与转化和 Gain，最后再筛选输出。直接把 Solved Exile 最终冰伤乘三会连火转冰都多乘。该模型是单独的研究项目，这个 MCP 不会自动套用。
- 想做预算排序可参考 [Next Upgrade](https://github.com/liuzhanhao-923/poe2-next-upgrade)。先排除缺属性、精魂、技能栏、抗性、词缀冲突的组合；再用同区服同赛季可比挂单的中位数估价。工具不查实时市集，不代买。

## 隐私与排错

- 只有明确给出的受支持网址才触发构筑下载。仅向 pobb.in 或 app.solvedexile.com 发匿名 HTTPS GET，不带 Cookie、不跟重定向、不递归访问构筑里的链接。网站能看到你请求的链接和 IP。CLI 不跟随文件或标准输入里的网址。下载失败直接停止。
- Solved Exile 分享网址仅尝试 `https://app.solvedexile.com/b/ID`、`/u/作者/名称` 和 `/poe2#b=ID` 的标准英文标识。只接受页面公开数据中能明确读到的单份完整构筑。不要为测试创建新分享，直接用 Copy build code 即可。


- MCP 不接本机路径，AI 客户端能看到你给它的内容，包括变体码里保留的原始字段。敏感档案优先本地用 CLI，仅把摘要提供给 AI。不要分享自己的 mcp.local.json、.venv、日志、账号、备注或原始导出。
- 实时读取需要用人工示例在线加载官方网页，然后在新的临时浏览器上下文阻断网络，才导入实际构筑；不读取已登录浏览器，不自动发布，不在失败后改成在线导入。它依赖第三方网页代码，不能当作独立的离线安装包。用本地码或 XML 检查、对照、生成戒指或宝石副本、读内置记录和做已知命中次数的算术都不需要联网。
- 用 `python -B -m unittest discover -s tests` 做离线回归，用 `python scripts/check.py` 测 MCP，加 `--live` 测官网，加 `--pob` 测可选 CLI，均用包内虚拟环境的 Python。网页卡住先确认英文页面、Chrome 可启动、能加载公开资源。请单次运行，两次间隔至少 6 秒。
- 同名组冲突时先在副本中消除歧义。仅枚举当前技能的 Stat set 单选项，不自动切换装备、目标或场景。读不到时别用侧栏总秒伤代替。
- 这是第三方参考实现，页面改版可能需要调整 scripts/engine.py 和 scripts/isolated.py。已在 Windows、Python 3.12 和 Chrome 实测，其他平台未实测。
