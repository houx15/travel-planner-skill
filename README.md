# Travel Planner · 旅行规划

一个中文旅行规划 Skill，适用于有联网检索和本地文件能力的模型。输入旅行想法后，先比较方向。收到你的选择后，才开始查预订和制作交互式网页。支持一天无住宿、多日城市游及长途自驾。

**遇到条件冲突，先让旅行者决定。** 缺价时查第二个渠道、算清还能花多少。预算可能超支或节奏太紧时，先比较保持原条件、缩短到哪一天、具体删换哪一段、增加多少预算，说明实际少玩什么、净省多少。用户确认后再细化。详见 [选择流程](travel-planner/references/choices.md) 和 [分版本试用记录](evals/status.md)。

历史版本 3ed2800 曾通过费城 1 天、东京 3 天、北海道 20 天同版规划复核。新版单独复测英国 20 天，不沿用旧版成绩。

## 使用

将仓库内的 `travel-planner` 整个目录复制到 `~/.codex/skills/` 下，保留其中的 agents、assets、references 和 scripts。已有同名 Skill 时先比较版本。打开一个新会话，输入类似下面的需求。

> $travel-planner 我想和朋友春天去日本三天，想逛庭园、老街，也想留半天随意走。请一起问完你需要的信息。

1. 集中回复问题，暂时不知道的填「请推荐」。
2. 比较路线、体验、交通和费用。追问不会启动长时间制作。选好后可以说「保留日期和预算，接受第二条路线。先核关键报价」或「选第一条，确认交通，继续做详细计划」。只有愿意接受未核金额时才选择先看待核稿。
3. 打开交付目录中的 index.html。点地图和日期定位每天的行程，点地名打开导航，展开当天详情看可选活动与备选路线。
4. 点照片放大并查看出处。在「行程与预算」查看交通与集合、住宿、租车、门票与预约和预算明细。无关栏目会隐藏。在预算明细中录入报价，查看每日、全团和人均变化。报价和待办勾选只保存在当前浏览器。
5. 更新行程时，给 Skill 原目录与变更要求。保留 reservations.md、plan.json、route-review.md、trip.json、地图和照片，以便重查交通、预订、预算和待办。

网页可直接打开。使用本地照片和 map.json 时，实景和底图随网页一起保存。导航、在线底图及外部照片需要网络。保留原始照片、底图和数据，以便后续修改。价格预留不代表供应商实际报价。临行前复核开放、班次和订单。不会自动订票、付款、取消或发布网页。

## 开发与验证

渲染器需要 Python 3.9 或更高版本，无需第三方 Python 包。数据字段见 [网页数据](travel-planner/references/web.md)。在仓库目录运行以下命令，渲染器会写入输入文件旁的 index.html。

```sh
python3 travel-planner/scripts/check_plan.py /path/to/plan.json
python3 travel-planner/scripts/build.py /path/to/trip.json --check-delivery
python3 -B evals/reproduce.py /path/to/test-trip
python3 -B -m unittest discover -s evals
```

先按 [路线审查](travel-planner/references/planning.md) 审查每一天，再从同一数据生成网页。脚本只能发现一部分矛盾。独立评审必须按 [评审方法](evals/rubric.md) 复算时间、替换相似日、核查交通和实价。独立会话的测试方法见 [场景](evals/scenarios.md)，现有证据及限制见 [试用记录](evals/status.md)。浏览器验证需要可供 Node.js 加载的 Playwright 和 Chromium。已有 Chromium 时可用 CHROMIUM_PATH 指定可执行文件。测试目录应仅包含可在浏览器中打开的受信任样例。命令会在其内保存手机和桌面截图及 browser.json。若有已配置却未实际显示的图片，测试退出码非零，查看 imageFailures 可定位相应日期。

```sh
REVIEW_ALL=1 node evals/browser.cjs /path/to/test-trip
```

地图使用 Leaflet 1.9.4，随包附带 [许可声明](travel-planner/assets/leaflet-LICENSE)。可选离线底图由 [OpenFreeMap](https://openfreemap.org/) 的 [OpenMapTiles](https://www.openmaptiles.org/) 矢量数据或 Overpass 地理数据生成，来源为 [OpenStreetMap](https://www.openstreetmap.org/copyright)。行程与预订、协作账本、私人地址均无需放入 Skill。
