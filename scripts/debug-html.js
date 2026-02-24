#!/usr/bin/env node
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();
  
  await page.goto('http://localhost:3000', { waitUntil: 'networkidle' });
  await page.waitForTimeout(2000);
  
  // Get all select elements
  const selects = await page.$$eval('select', selects => 
    selects.map(s => ({
      name: s.name,
      id: s.id,
      value: s.value,
      options: Array.from(s.options).map(o => o.value + ':' + o.text)
    }))
  );
  
  console.log('All select elements:');
  console.log(JSON.stringify(selects, null, 2));
  
  // Get the page HTML around database section
  const html = await page.content();
  const dbSection = html.match(/Database Settings[\s\S]{0,2000}/);
  if (dbSection) {
    console.log('\nDatabase section HTML snippet:');
    console.log(dbSection[0].substring(0, 1500));
  }
  
  await browser.close();
})();
