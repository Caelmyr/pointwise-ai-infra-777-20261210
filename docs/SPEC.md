# 记录及接口

分别用整数毫度记录方向、容许误差和校正范围。预测和真值都允许用等价的整圈表示。角度输出统一到 `0` 至 `359999`。时刻是同一班次下的非负逻辑时钟，`cutoff` 含等号。

## 共同显示零点与方向容差

预测件或参考件加减任意整圈（`360000` 毫度）都表示同一物理方向。每个有符号角差先折叠到 `(-180000, 180000]`：恰好半圈记为 `+180000`，半圈两侧的相反显示符号是两个独立方向，不得取平均互相抵消。

每条已验签参考允许的补偿是一个以其有符号角差为中心、半径为其容差的整数闭区间。同一装配头各参考的区间按整圈平移到同一条展开轴后求交，得到该头的可行补偿区间；没有任何整圈平移可与运行区间相交的参考记为 `incompatible_references`。区间再与设备调整窗 `[-max_trim, +max_trim]`（边界含等号）相交，得到允许区间。允许区间为空记为 `outside_trim_window`；实际宽度大于 `max_width` 记为 `wide_interval`，上下界相等或实际宽度恰等于门槛都可用于装配。最终补偿取允许区间的整数向下中点 `(low+high)//2`，因此同批参考任意重排、同值整圈改写都给出同一结果。真实零补偿仍是有效装配。

装配头状态按以下顺序判定并作为工单原因保留：`no_reference`（无任何已验签参考）、`low_support`（参考数少于章程数量）、`incompatible_references`（参考方向互不兼容）、`outside_trim_window`（只支持窗外补偿）、`wide_interval`（允许区间仍宽于装配门槛）、`ready`（按向下中点签发）。装配设定角在新坐标中为 `(原始预测显示角 + 补偿) mod 360000`，与原预测指向同一物理方向。复核页同时保留未折叠的原始显示角差、参考修订和装配头修订，用于解释旧派单。

| 类型 | 持久化身份 | 主要内容 |
| --- | --- | --- |
| `head` | 班次、装配格、装配头、修订 | 启用或暂停、收件台和到达时刻 |
| `module` | 班次、模型、件号、修订 | 装配格、预测角、装配头、参考件或装配件 |
| `reading` | 班次、模型、件号、修订 | 预测及装配头绑定、方向、容许误差、验签状态 |

`sample_data/initial.ndjson` 是初始快照数据，`revised.ndjson` 是迟到的台检证据。`opening.json`、`followup.json` 是两个截止的配置。HTTP `POST /ingest` 接收 `{"events":[...]}`，`POST /evaluate` 接收配置，`POST /publish` 接收 `{"name":"opening","prior":null}`。

- `GET /module?item=seam-a-m0` 给出实际装配或返测去向及历史源证据。
- `GET /queue?cell=seam&route=remeasure&limit=10` 支持筛选和 `after` 游标。
- `GET /reports/alignment?name=opening` 获取具名复核页。
- `GET /export`、`GET /compare?before=opening&after=followup`、`GET /verify`、`GET /status` 分别给出工单、变化、凭证和活动历史。

内容使用 JSON。无效请求返回 400，未知对象返回 404，版本写入或活动指针冲突返回 409。
