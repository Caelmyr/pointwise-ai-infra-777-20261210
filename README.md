# AxisReceipt 模组方向复核台

装配班组接收模组方向预测、装配头状态和离线台参考。复核台为待装模组签发具体装配角或返测工单，交班时仍可访问早先签发。

## 本机运行

需要 Python 3.11，依赖 Python 标准库。以下命令在项目根目录执行。

```sh
export PYTHONPATH="$PWD/src"
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 -m axisreceipt --db /tmp/axis-demo.sqlite demo
python3 -m axisreceipt --db /tmp/axis-demo.sqlite report alignment
python3 -m axisreceipt --db /tmp/axis-demo.sqlite module seam-a-m0
python3 -m axisreceipt bench --modules 1000
python3 -m axisreceipt fuzz --trials 12
```

`demo` 冻结 `opening` 和 `followup`。干净数据库第一次运行会将 `opening` 签发为活动工单。用 `--name followup` 访问另一份冻结报告。

## 班组交接

`ingest` 接收 NDJSON，`evaluate` 接收班次配置。`publish followup --prior opening` 需要携带当前已看到的活动版。`queue` 可持续领单，`export` 返回整班工单，`module` 查询具体模组的证据和去向。`verify` 核验冻结凭证。用 `compare opening followup` 比较两份冻结工单。用 `publish opening --prior followup` 回拨。

## 共同显示零点与工单判据

所有角差先折叠到共同有符号零点 `(-180000, 180000]`，加减整圈视为同一物理方向；半圈附近的相反符号不会取平均抵消。每个启用装配头把各已验签参考的容差闭区间按整圈平移求交，再与调整窗 `[-max_trim, +max_trim]` 相交。允许区间宽度不超过 `max_width`（含等号）时取向下中点 `(low+high)//2` 作为补偿，装配设定为 `(预测显示角 + 补偿) mod 360000`；否则该头实物模组按 `no_reference`、`low_support`、`incompatible_references`、`outside_trim_window` 或 `wide_interval` 走返测。复核页保留未折叠的原始显示角差、参考/装配头修订、可行区间、允许区间和取值依据。

复跑样例（在项目根目录，先用独立空目录存放数据库）：

```sh
export PYTHONPATH="$PWD/src"
rm -f /tmp/axis-demo.sqlite*
python3 -m axisreceipt --db /tmp/axis-demo.sqlite demo
python3 -m axisreceipt --db /tmp/axis-demo.sqlite module seam-a-m0   # assemble, trim 2000, setting 1500
python3 -m axisreceipt --db /tmp/axis-demo.sqlite module cross-a-m0  # remeasure, outside_trim_window
python3 -m axisreceipt --db /tmp/axis-demo.sqlite report alignment
python3 -m axisreceipt --db /tmp/axis-demo.sqlite bench --modules 1000
```

`seam` 的三个参考在共同零点下都是 `+2000` 毫度，故按 `+2000` 签发装配；`cross` 的参考只支持约半圈（`179800..180200`）的窗外补偿，半圈相反符号不再平均成零，模组转返测。`violet` 的欠证头在 `opening` 保留返测与补证单，`revised.ndjson` 到达后于 `followup` 领到装配单；回拨到 `opening` 后旧工单按原证据冷读。

## HTTP 与容器

`python3 -m axisreceipt --db /tmp/axis-demo.sqlite serve` 在 `127.0.0.1:18454` 提供同一控制台。`GET /routes` 列出接口，字段见 [SPEC](docs/SPEC.md)。

可选容器命令是 `docker compose up --build -d`。宿主端口 18454，SQLite 保存在命名卷。用 `docker compose down` 停止服务。
