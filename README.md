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

## HTTP 与容器

`python3 -m axisreceipt --db /tmp/axis-demo.sqlite serve` 在 `127.0.0.1:18454` 提供同一控制台。`GET /routes` 列出接口，字段见 [SPEC](docs/SPEC.md)。

可选容器命令是 `docker compose up --build -d`。宿主端口 18454，SQLite 保存在命名卷。用 `docker compose down` 停止服务。
