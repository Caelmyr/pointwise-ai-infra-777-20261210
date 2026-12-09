# 记录及接口

分别用整数毫度记录方向、容许误差和校正范围。预测和真值都允许用等价的整圈表示。角度输出统一到 `0` 至 `359999`。时刻是同一班次下的非负逻辑时钟，`cutoff` 含等号。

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
