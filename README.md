# RobotSpareBin order bot

Run the [RobotSpareBin demo](https://robotsparebinindustries.com/#/robot-order)
headlessly and save an illustrated PDF for every order in the site's CSV.

## Run

Use [RCC](https://github.com/joshyorko/rcc/releases) v18.20.0 or newer.
The first run needs network access for dependencies and Chromium.

```sh
rcc ht vars
rcc run -t "Run Task" --silent
```

[Actions Robot Utils](https://github.com/joshyorko/actions/tree/community/robot-utils)
reports progress and retries in the terminal and in `output/log.html`.
The bot retries explicit rejections up to eight total attempts per order.
If the browser closes or a result times out, the task stops. Rerunning starts
the entire demo batch again.

## Results

- `output/receipts_archive.zip` contains only the last successful batch.
  A failed run leaves any previous archive in place.
- `output/receipts/` and `output/screenshots/` hold individual files by
  order number. These can include files from earlier runs.

Receipts include delivery addresses. Review artifacts before sharing.

## Development

[conda.yaml](conda.yaml) uses RCC provider shorthand with Rattler for Conda
and uv for PyPI. Keep pip installed for RPA.core's system certificate check.

Run the retry tests without submitting orders.

```sh
rcc task script --silent -- python -m unittest -v test_tasks
```
