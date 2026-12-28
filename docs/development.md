# 开发与验证

[回到使用说明](../README.md) · [技能入口](../travel-planner/SKILL.md) · [测试场景](../evals/scenarios.md)

## 本地构建

以下命令在仓库根目录运行。规划校验和 HTML 渲染使用 Python 3.9+ 标准库。将 `trip` 指向自己生成的完整行程源目录。示例 ZIP 只提供成品和署名，不能代替源目录。

```sh
trip="/path/to/your-trip"
python3 -B travel-planner/scripts/check_plan.py "$trip/plan.json" --challenge
python3 -B travel-planner/scripts/build.py "$trip/trip.json" --check-delivery
python3 -B evals/reproduce.py "$trip"
```

先读 [路线审查](../travel-planner/references/planning.md) 和 [网页数据](../travel-planner/references/web.md)。同目录须有 `reservations.md`、`plan.json`、`route-review.md`、`trip.json` 及引用的本地资源。构建会写入同目录的 `index.html`，改期前另存旧版。最后一条命令在临时目录重新构建并比较 HTML，检查是否存在无法从原始数据复现的手工修改。

## 自动化检查

使用时区字段时，Python 的 zoneinfo 需要系统 IANA 时区库。系统没有该库时可安装 tzdata。贴士页的天气检查使用模拟响应，实际查询只在读者点击后发出。

```sh
python3 -B -m unittest discover -s evals
```

在已安装 Playwright 和 Chromium 的 Node.js 环境中，用可信行程检查窄屏与桌面布局。若已有兼容的 Chromium，可通过 `CHROMIUM_PATH` 指定可执行文件。浏览器脚本会将截图与 `browser.json` 写入测试目录。

```sh
REVIEW_ALL=1 node evals/browser.cjs "$trip"
# 出行贴士。使用模拟时钟和模拟天气响应，不访问真实预报服务
node evals/tips.cjs "$trip"
# 仅对有可切换方案的行程执行
node evals/options.cjs "$trip"
```

检查未加载的图像、地点能否展开、预算与待办能否保存，以及换方案后导航、日程和金额是否一致。浏览器错误和图片失败信息见 `browser.json`。不要把带个人信息的生成目录、订单或日志提交到仓库。

## 独立验收

用新会话单独测试 [一天、三天和二十天](../evals/scenarios.md)。保留生成者的原稿，按 [评审方法](../evals/rubric.md) 从入口走到出口，核实最弱的一天、最相似的两天、最紧的转场、替代方案和全员费用。脚本通过无法证明某间房有库存，也无法替旅行者判断某一天值不值得去。

[东京示例](../examples/CREDITS.md) 的路线来自历史测试，使用新版渲染器重建。不同版本的验收范围见 [测试状态](../evals/status.md)。Leaflet 1.9.4 的许可见 [leaflet-LICENSE](../travel-planner/assets/leaflet-LICENSE)。
