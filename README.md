<div align="center">
  <img src="docs/images/mark.svg" width="68" alt="">
  <h1>Travel Planner · 旅行规划</h1>
  <p><strong>和 AI 一起定路线，生成带地图、每日指引、备选方案和分日预算的旅行手册。</strong></p>
  <p>
    <a href="#快速开始">快速开始</a> ·
    <a href="https://raw.githubusercontent.com/houx15/travel-planner-skill/main/examples/tokyo.zip">下载示例</a> ·
    <a href="#安装到-codex">安装</a> ·
    <a href="travel-planner/SKILL.md">查看 Skill</a>
  </p>
</div>

![东京三日旅行手册。电脑上展示浅草寺的游览顺序、照片、餐饮和住宿，手机上显示三天的地图与日期入口。](docs/images/tokyo.jpg)

<p align="center"><sub>东京三日 · 电脑与手机预览　·　<a href="examples/CREDITS.md">照片和地图来源</a></sub></p>

## 快速开始

**只用一次，可以不安装。** 把下面整段发给能读取 GitHub、联网查资料并运行 Python 的 AI，改掉最后一行就能开始。

```text
请使用这个旅行规划 Skill 帮我安排行程。
https://github.com/houx15/travel-planner-skill/tree/main/travel-planner

读取整个 travel-planner 目录，从 SKILL.md 开始。先一次问完缺少的信息，
给出路线、交通、每天的强度和预算取舍，等我确认再查预订、做图文网页。

我想和朋友去东京玩三天，喜欢庭园和老街，想留半天随意逛。
```

AI 读不到 GitHub 时，[下载仓库 ZIP](https://github.com/houx15/travel-planner-skill/archive/refs/heads/main.zip)，解压后把整个 `travel-planner/` 目录交给它。只复制 `SKILL.md` 会缺少核查脚本和网页模板。只能聊天的 AI 可以讨论路线，无法独立生成和验证完整网页。

## 先试一份成品

[**下载东京三日手册（ZIP，约 5.2 MB）**](https://raw.githubusercontent.com/houx15/travel-planner-skill/main/examples/tokyo.zip) · 解压后用浏览器打开 `index.html`，无需安装或启动服务器。示例使用模拟旅客和当时查到的价格，供体验操作。

| 想试什么 | 在手册里怎么做 |
| --- | --- |
| 明天几点出门，要提前准备什么？ | 打开 **出行贴士**，勾选行李，点 **4/14** 看早餐提醒、出发时间和临时调整，再打开当天地图。 |
| 第二天下雨怎么办？ | 点 **4/14 → 当日详情**。看六义园从哪个门进、雨天在哪折返，下午雕塑馆临时闭馆还能去哪。 |
| 最后一天换个馆，还赶得上回程吗？ | 把顶部 **行程方案** 从「西洋美术馆」切到「东京国立博物馆」，对照第三天的展厅、取行李和到站时间。 |
| 房价涨了，还能守住 10 万日元吗？ | 保留「西洋美术馆」，点 **行程与预算 → 预算明细 → 录入实际报价**。在「丸谷禁烟双床」填 `62000`，这是两人两晚总额。 |

房费从 49,600 涨到 62,000 日元后，两人全程估算变成 **93,160–102,648 日元**。按高值算，超出 2,648 日元。点「恢复原估算」即可重试。

![电脑预算页显示房价调整后的每日支出、两人合计和超支提醒。手机展示第二天的步行地图和分段指引。](docs/images/budget.jpg)

![东京行前准备，包含行李清单、按日核查的提醒与公开天气点](docs/images/preparation.png)

手册里的报价、行李和待办保存在当前浏览器，转发文件不会同步勾选状态。示例内置照片与底图。到出行日期附近，点「查询预报」会将选中的公开景点坐标与时区发给 [Open-Meteo](https://open-meteo.com/en/terms)（仅限非商业使用）。实时导航、天气和预订页面需要联网。

## 从想法到出发

**先定路线。** 一次说清日期、同行人、体力、预算和必去地点。不确定的可以写「请推荐」。先看去哪些地方、住几个基地、开车还是坐公交、哪天最累。你可以先追问「转场堵一小时怎么办」，确认方向后才开始细化。

**再查影响成行的预订。** 先看最难订的几晚、长途交通、门票和取消条件。若预算吃紧，比较缩短日期、提高预算、删换一段各能保住什么。查不到的价格单列，给出还能花多少，由你决定是否继续。

**最后排每天怎么玩。** 把游览、接驳、停车、吃饭和休息分开算。每天写清从哪里进、先看什么、何时折返、天气变坏怎么改。餐饮和沿途选择放在路线确定之后。

> **英国 20 天测试中，为什么去掉了 £760 的住宿？**
>
> 四位成人要两间双床卧室。候选度假屋有两间标为 twin 的房间，但同系列有些床只有约 61 厘米宽，无法确认这套房的四张床都适合成人。规划助手撤掉了这笔价格，换查能申请拆床的房源。
>
> 四人总预算 £7,500，其他费用按高值算是 £6,602.20。于是七晚整租**最多能花 £897.80**。这条线能用来筛房，房源是否有空、最终多少钱仍待确认。[查看这次测试](evals/trials.md#fe443b7--英国原条件完整待核稿及换住)

## 安装到 Codex

经常规划旅行，可以把下面这句话发给 Codex。安装完成后打开新会话。

```text
请从以下链接安装 travel-planner 到我的个人 skills 目录。
https://github.com/houx15/travel-planner-skill/tree/main/travel-planner
如果已经安装，请先比较版本，保留本地修改。
```

<details>
<summary>也可以手动安装（macOS / Linux）</summary>

在终端运行。只复制技能目录，若已有同名目录则保留原内容。

```sh
git clone --depth 1 https://github.com/houx15/travel-planner-skill.git &&
cd travel-planner-skill &&
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills" &&
mkdir -p "$skills_dir" &&
if [ -e "$skills_dir/travel-planner" ]; then
  echo "已有 travel-planner，请先比较版本。"
else
  cp -R travel-planner "$skills_dir/"
fi
```

安装后应能找到 `skills/travel-planner/SKILL.md`，同级还有 `agents/`、`assets/`、`references/` 和 `scripts/`。

</details>

### 可以这样开场

**当天往返** · 打开就能看分时行程、地图和分段导航。无需住宿，优先卡住末班车和步行上限。

```text
$travel-planner 两个人周六从曼哈顿坐火车去费城，晚上十点前回来。
喜欢老街和市场，步行不超过 7 公里。每人含车票 180 美元。
```

**长途自驾** · 先比较路线和费用，再决定要不要少去一个地方。

```text
$travel-planner 四个成年人从伦敦出发，自驾英格兰和威尔士 20 天。
总预算 7,500 英镑，不含机票。要两间双床房，每天尽量开车不超过 3 小时。
如果预算吃紧，对比少玩两天和保留 20 天但删掉一站的实际差价。
```

**修改已有行程** · 把上一次的整个行程目录交给 AI。

```text
$travel-planner 把中间一晚挪给相邻的住宿基地，其他日期保持不变。
先告诉我多开多久、房价怎么变、行李放哪。等我确认后再更新手册并保留旧版。
```

## 文件和验证

| 想做什么 | 需要保留什么 |
| --- | --- |
| 发给同行人 | 打开 `index.html` 检查照片和地图是否内置，分享前移除私人地址、订单号和个人信息。 |
| 接着修改 | 保存整个行程目录，包括 `plan.json`、`trip.json`、`reservations.md`、`route-review.md`、地图和照片。 |
| 复核规划质量 | 对照 [评审方法](evals/rubric.md) 检查道路、体力、开放时间、价格依据和备选，再看 [分版本记录](evals/status.md)。 |

Skill 不会下单、付款或取消订单。出发前请重新核对班次、开放公告和最终报价。

[开发与验证](docs/development.md) · [网页数据格式](travel-planner/references/web.md) · [路线审查](travel-planner/references/planning.md) · [需求取舍](travel-planner/references/choices.md) · [图片与地图许可](examples/CREDITS.md)
