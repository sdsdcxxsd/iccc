import base64
import os
import re
import time
from urllib.parse import urljoin, urlparse

import requests
from selenium import webdriver
from selenium.webdriver.common.by import By

URL = "http://ithub.role.ru/download_media.html"
OUT_DIR = "result"
os.makedirs(OUT_DIR, exist_ok=True)

options = webdriver.ChromeOptions()
options.add_argument("--window-size=1920,1080")
driver = webdriver.Chrome(options=options)


def save_url(src, base=URL):
    """скачивание файла по ссылке"""
    src = urljoin(base, src)
    name = os.path.basename(urlparse(src).path) or "image.jpg"
    path = os.path.join(OUT_DIR, name)
    r = requests.get(src, timeout=30)
    r.raise_for_status()
    with open(path, "wb") as f:
        f.write(r.content)
    print("Изображение сохранено:", path, "<-", src)
    return path


def find_and_save_image():
    for _ in range(10):
        imgs = driver.find_elements(By.TAG_NAME, "img")
        if imgs:
            src = imgs[0].get_attribute("currentSrc") or imgs[0].get_attribute("src")
            if src and src.startswith("data:"):
                data = src.split(",", 1)[1]
                path = os.path.join(OUT_DIR, "image.png")
                with open(path, "wb") as f:
                    f.write(base64.b64decode(data))
                print("Изображение сохранено:", path)
                return path
            if src:
                return save_url(src)
        time.sleep(1)

    for css, attr in [("source[srcset]", "srcset"), ("video[poster]", "poster"), ("a[href]", "href")]:
        for el in driver.find_elements(By.CSS_SELECTOR, css):
            val = el.get_attribute(attr) or ""
            m = re.search(r"\S+\.(?:png|jpe?g|gif|webp|svg)", val, re.I)
            if m:
                return save_url(m.group(0))

    bg = driver.execute_script(
        """
        for (const el of document.querySelectorAll('*')) {
            const b = getComputedStyle(el).backgroundImage;
            if (b && b.startsWith('url(')) return b.slice(5, -2);
        }
        return null;
        """
    )
    if bg:
        return save_url(bg)

    canvases = driver.find_elements(By.TAG_NAME, "canvas")
    if canvases:
        data_url = driver.execute_script("return arguments[0].toDataURL('image/png');", canvases[0])
        path = os.path.join(OUT_DIR, "canvas.png")
        with open(path, "wb") as f:
            f.write(base64.b64decode(data_url.split(",", 1)[1]))
        print("Canvas сохранен:", path)
        return path

    for frame in driver.find_elements(By.TAG_NAME, "iframe"):
        driver.switch_to.frame(frame)
        imgs = driver.find_elements(By.TAG_NAME, "img")
        if imgs:
            src = imgs[0].get_attribute("src")
            base = driver.current_url
            driver.switch_to.default_content()
            return save_url(src, base)
        driver.switch_to.default_content()

    return None


try:
    driver.get(URL)
    time.sleep(2)

    result = find_and_save_image()

    driver.execute_script("window.scrollTo(0, 0);")
    width = driver.execute_script("return document.documentElement.scrollWidth")
    height = driver.execute_script("return document.documentElement.scrollHeight")
    driver.set_window_size(width, height)
    time.sleep(1)
    screenshot_path = os.path.join(OUT_DIR, "screenshot.png")
    driver.save_screenshot(screenshot_path)
    print("Скриншот сохранен:", screenshot_path)

finally:
    driver.quit()