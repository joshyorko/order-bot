from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

import pandas as pd
from actions.robot_utils import ProgressTracker, Redactor, RobotLog, runtime_logging
from robocorp import browser, log
from robocorp.tasks import get_output_dir, task
from RPA.HTTP import HTTP
from RPA.PDF import PDF


SITE = "https://robotsparebinindustries.com"
MAX_ATTEMPTS = 8
logger = RobotLog(Redactor(keys=["address"]))


@task
def order_robots_from_RobotSpareBin():
    """Order the demo robots and publish a complete batch of illustrated receipts."""
    output = get_output_dir()
    with runtime_logging(), log.suppress_variables(), TemporaryDirectory(dir=output) as tmp:
        work = Path(tmp)
        logger.info("Downloading RobotSpareBin orders")
        csv = work / "orders.csv"
        HTTP().download(f"{SITE}/orders.csv", target_file=str(csv))
        orders = pd.read_csv(csv).to_dict("records")
        numbers = [row["Order number"] for row in orders]
        if (
            not orders
            or any(type(n) is not int or n <= 0 for n in numbers)
            or len(set(numbers)) != len(numbers)
        ):
            raise ValueError("Expected a nonempty batch with unique positive order numbers")

        browser.configure(headless=False, screenshot="on")
        browser.goto(f"{SITE}/#/robot-order")
        page = browser.page()
        pdf = PDF()
        progress = ProgressTracker("Receipts", len(orders), interval_percent=5, emit=logger.info)
        retries = 0
        archive = work / "receipts_archive.zip"
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as batch:
            for index, order in enumerate(orders, 1):
                number = order["Order number"]
                logger.info("Processing order %d", number)
                if index > 1:
                    page.locator("#order-another").click()
                page.get_by_role("button", name="OK", exact=True).click()
                setup_order(page, order)
                retries += place_order(page, number)
                receipt = save_receipt(page, pdf, output, number)
                batch.write(receipt, receipt.name)
                progress.update(index, detail=f"Order {number} saved")

        archive.replace(output / archive.name)
        summary = f"Saved {len(orders)} receipts to {archive.name} after {retries} retries"
        logger.info(summary)
        logger.html(summary)


def setup_order(page, order):
    page.select_option("#head", str(order["Head"]))
    page.check(f'#id-body-{order["Body"]}')
    page.get_by_role("spinbutton").fill(str(order["Legs"]))
    page.fill("#address", order["Address"])
    page.get_by_role("button", name="Preview").click()
    page.locator("#robot-preview-image").wait_for()


def place_order(page, number):
    """Retry only explicit rejections. An unknown outcome must stop the batch."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        page.locator("#order").click()
        page.locator("#receipt, .alert-danger").first.wait_for(timeout=10000)
        if page.locator("#receipt").is_visible():
            return attempt - 1
        if attempt < MAX_ATTEMPTS:
            logger.warning(
                "Order %d rejected. Retrying (%d/%d)", number, attempt + 1, MAX_ATTEMPTS
            )
    raise RuntimeError(f"Order {number} rejected after {MAX_ATTEMPTS} attempts")


def save_receipt(page, pdf, output, number):
    receipts = output / "receipts"
    screenshots = output / "screenshots"
    receipts.mkdir(exist_ok=True)
    screenshots.mkdir(exist_ok=True)
    receipt = receipts / f"{number}_store_receipt.pdf"
    image = screenshots / f"{number}_screenshot_robot.png"
    preview = page.locator("#robot-preview-image")
    preview.locator("img").evaluate_all(
        "images => Promise.all(images.map(image => image.decode()))"
    )
    preview.screenshot(path=str(image))
    pdf.html_to_pdf(page.locator("#receipt").inner_html(), str(receipt))
    pdf.add_files_to_pdf(files=[image], target_document=receipt, append=True)
    return receipt
