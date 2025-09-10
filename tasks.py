from robocorp.tasks import task
from robocorp import browser
from RPA.HTTP import HTTP
from RPA.Tables import Tables
from RPA.PDF import PDF
from RPA.Archive import Archive
import os

@task
def order_robots_from_RobotSpareBin():
    """
    Orders robots from RobotSpareBin Industries Inc.
    Saves the order HTML receipt as a PDF file.
    Saves the screenshot of the ordered robot.
    Embeds the screenshot of the robot to the PDF receipt.
    Creates ZIP archive of the receipts and the images.
    """
    try:
        browser.configure(slowmo=100)
        open_robot_order_website()
        download_csv_file()
        fill_order_form_with_orders()
        archive_recipts()
    except Exception as e:
        print(f"Error: {e}")


def open_robot_order_website():
    """
    Opens the robot order website.
    """
    browser.goto("https://robotsparebinindustries.com/#/robot-order")


def download_csv_file():
    """
    Downloads the CSV file.
    """
    http = HTTP()
    http.download("https://robotsparebinindustries.com/orders.csv")


def get_orders():
    """
    Gets the orders.
    """
    tables = Tables()
    orders = tables.read_table_from_csv("orders.csv")
    return orders


def fill_order_form_and_submit(order):
    """
    Fills the order form and submits it.
    """
    close_annoying_modal()

    page = browser.page()

    page.select_option("#head", str(order["Head"]))
    page.check(f"input[name='body'][value='{order['Body']}']")
    page.fill("input[placeholder='Enter the part number for the legs']", str(order["Legs"]))
    page.fill("#address", order["Address"])
    preview_order()
    click_order_button_while_exists()

    order_number = order['Order number']

    pdf_file_path = store_receipt_as_pdf(order_number)
    print(f"Receipt saved as: {pdf_file_path}")

    screenshot_path = screenshot_robot(order_number)
    print(f"Robot screenshot saved as: {screenshot_path}")

    embed_screenshot_to_receipt(screenshot_path, pdf_file_path)
    print(f"Screenshot appended to receipt: {pdf_file_path}")

    order_another_robot()


def extract_receipt_data():
    """
    Extracts receipt data from the receipt div.
    """
    page = browser.page()

    page.wait_for_selector("#receipt", timeout=10000)

    receipt_html = page.inner_html("#receipt")

    order_datetime = page.text_content("#receipt > div:nth-child(2)")
    if not order_datetime:
        order_datetime = page.text_content("#receipt div:nth-child(2)")

    order_code = page.text_content("#receipt p.badge.badge-success")
    if not order_code:
        order_code = page.text_content("#receipt .badge")

    address = page.text_content("#receipt > p:nth-child(4)")
    if not address:
        address = page.text_content("#receipt p:nth-child(4)")

    head = page.text_content("#receipt #parts > div:nth-child(1)")
    if not head:
        head = page.text_content("#receipt #parts div:nth-child(1)")

    body = page.text_content("#receipt #parts > div:nth-child(2)")
    if not body:
        body = page.text_content("#receipt #parts div:nth-child(2)")

    legs = page.text_content("#receipt #parts > div:nth-child(3)")
    if not legs:
        legs = page.text_content("#receipt #parts div:nth-child(3)")

    thank_you_message = page.text_content("#receipt > p:last-child")
    if not thank_you_message:
        thank_you_message = page.text_content("#receipt p:last-child")

    return {
        "order_datetime": order_datetime or "",
        "order_code": order_code or "",
        "address": address or "",
        "head": head or "",
        "body": body or "",
        "legs": legs or "",
        "thank_you_message": thank_you_message or ""
    }


def store_receipt_as_pdf(order_number):
    """
    Stores the receipt as a PDF with extracted data.
    """
    receipt_data = extract_receipt_data()

    # Create HTML content for PDF
    html_content = f"""
    <html>
    <body style="font-family: Arial, sans-serif; margin: 20px;">
        <h1 style="color: red; font-weight: bold;">Receipt</h1>
        <p>{receipt_data['order_datetime']}</p>
        <p><strong>{receipt_data['order_code']}</strong></p>
        <p>{receipt_data['address']}{receipt_data['head']}{receipt_data['body']}{receipt_data['legs']}</p>
        <p>{receipt_data['thank_you_message']}</p>
    </body>
    </html>
    """

    pdf = PDF()
    pdf_file_path = f"output/receipts/{order_number}.pdf"
    pdf.html_to_pdf(html_content, pdf_file_path)

    return pdf_file_path


def embed_screenshot_to_receipt(screenshot_path, pdf_file_path):
    """
    Embeds the robot screenshot into the PDF receipt by appending it to the end.
    """
    pdf = PDF()

    files = [
        pdf_file_path,
        screenshot_path
    ]

    pdf.add_files_to_pdf(files=files, target_document=pdf_file_path)


def screenshot_robot(order_number):
    """
    Screenshots the robot from robot-preview-image div.
    """
    page = browser.page()

    # Wait for robot preview image to appear
    page.wait_for_selector("#robot-preview-image", timeout=10000)

    robot_element = page.locator("#robot-preview-image")
    screenshot_path = f"output/robot_images/{order_number}.png"
    robot_element.screenshot(path=screenshot_path)

    return screenshot_path


def archive_recipts():
    """
    Archives the receipts.
    """
    archive = Archive()
    archive.archive_folder_with_zip(folder="output/receipts", archive_name="output/receipts/receipts.zip")


def submit_order():
    """
    Submits the order.
    """

    page = browser.page()
    page.click("text=Submit")


def preview_order():
    """
    Previews the order.
    """
    page = browser.page()
    page.click("text=Preview")


def close_annoying_modal():
    """
    Closes the annoying modal.
    """
    page = browser.page()
    page.click("text=OK")


def order_another_robot():
    """
    Orders another robot.
    """
    page = browser.page()
    page.click("text=Order another robot")


def click_order_button_while_exists():
    """
    Checks if button with id 'order' exists and clicks it while it exists.
    """
    page = browser.page()

    while True:
        try:
            order_button = page.query_selector("#order")
            if order_button is None:
                break

            page.click("#order")

            page.wait_for_timeout(1000)

        except Exception as e:
            print(f"Error clicking order button: {e}")
            break


def fill_order_form_with_orders():
    """
    Fills the order form.
    """
    orders = get_orders()

    for index, order in enumerate(orders):
        fill_order_form_and_submit(order)
