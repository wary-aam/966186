from pathlib import Path
import os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    launch={'headless':True,'args':['--no-sandbox']};path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium')
    if Path(path).exists():launch['executable_path']=path
    browser=p.chromium.launch(**launch);page=browser.new_page(viewport={'width':1440,'height':1100},accept_downloads=True);page.set_default_timeout(10000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content((ROOT/'dashboard/Air_Quality_Atlas.html').read_text(),wait_until='load');page.wait_for_selector('#rank .main-svg');page.wait_for_timeout(600);assert '24,850' in page.locator('#cards').inner_text();page.screenshot(path=str(ROOT/'validation/overview.png'),full_page=True)
    page.select_option('#city','Delhi');page.wait_for_timeout(400);assert '1,999' in page.locator('#cards').inner_text();page.click('#tab1');page.wait_for_selector('#heat .main-svg');page.wait_for_timeout(500);assert 'Delhi' in page.locator('#summary').inner_text();page.screenshot(path=str(ROOT/'validation/analysis.png'),full_page=True);page.select_option('#poll','PM10');page.wait_for_timeout(300);assert page.locator('#dist').evaluate("el => el.layout.xaxis.title.text") == 'PM10 (µg/m³)';page.click('#tab2');page.wait_for_selector('#map .main-svg');page.wait_for_timeout(500);assert 'Delhi' in page.locator('#stationtable').inner_text();page.screenshot(path=str(ROOT/'validation/geographic.png'),full_page=True);page.click('#reset');page.wait_for_timeout(250);assert '24,850' in page.locator('#cards').inner_text();page.select_option('#state','Delhi');page.wait_for_timeout(300);assert '1,999' in page.locator('#cards').inner_text();
    with page.expect_download() as dl:page.click('#export')
    assert dl.value.suggested_filename=='selected_city_days.csv';assert not errors,errors;browser.close();print('PASS: offline browser load, baseline KPIs, city/state/pollutant filters, three views, station detail, reset, CSV export; no JS errors.')
