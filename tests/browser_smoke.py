"""Smoke test only against a disposable seeded development database.
Install playwright separately; either install a browser or set CHROMIUM_EXECUTABLE.
Creates a real test order in that development database.
"""
import os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_EXECUTABLE"),headless=True,args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1440,"height":1000})
    errors=[]
    page.on("pageerror",lambda err:errors.append(str(err)))
    page.goto("http://127.0.0.1:8000/")
    page.get_by_text("Մեր ծաղկային հավաքածուն",exact=True).wait_for()
    page.locator(".product").first.wait_for()
    page.screenshot(path="/tmp/gf_desktop.png",full_page=True)
    page.get_by_role("button",name="EN",exact=True).click()
    assert page.get_by_text("Say it with flowers.",exact=True).is_visible()
    page.locator(".product .add-button").first.click()
    page.locator(".header-action").nth(1).click()
    page.get_by_role("button",name="Checkout",exact=True).click()
    page.locator('input[name="name"]').fill("UI test buyer")
    page.locator('input[name="phone"]').fill("+37400000000")
    page.locator('input[name="address"]').fill("Test address")
    page.get_by_role("button",name="Place order",exact=True).click()
    page.get_by_text("Thank you for your order!",exact=True).wait_for()
    assert page.get_by_text("Unpaid",exact=True).is_visible()
    page.screenshot(path="/tmp/gf_order.png")
    page.get_by_role("button",name="Close",exact=True).click()
    page.get_by_role("button",name="РУ",exact=True).click()
    assert page.get_by_text("Скажите это цветами.",exact=True).is_visible()
    page.set_viewport_size({"width":390,"height":844})
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(300)
    page.screenshot(path="/tmp/gf_mobile.png",full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),"mobile overflow"
    assert not errors,errors
    print("PASS: catalog, translations HY/EN/RU, cart, guest checkout, confirmation, mobile layout, no browser errors")
    browser.close()
