#!/usr/bin/env node
/**
 * Debug database type selection
 */

const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ 
    headless: false,
    slowMo: 500 
  });
  
  const context = await browser.newContext();
  const page = await context.newPage();
  
  try {
    console.log('Navigating to Gitea install page...');
    await page.goto('http://localhost:3000', { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    
    // Take initial screenshot
    await page.screenshot({ path: '/tmp/gitea-initial.png' });
    console.log('Initial screenshot saved');
    
    // Find the select element
    const selectHandle = await page.$('select[name="db_type"]');
    if (!selectHandle) {
      console.error('Could not find db_type select element!');
      return;
    }
    
    // Get current value
    const currentValue = await selectHandle.evaluate(el => el.value);
    console.log('Current database type:', currentValue);
    
    // Method 1: Click to open dropdown, then click option
    console.log('\nMethod 1: Using click and keyboard navigation...');
    await selectHandle.click();
    await page.waitForTimeout(500);
    
    // Press Down arrow multiple times to reach SQLite3
    // MySQL is usually first, then PostgreSQL, then MSSQL, then SQLite3
    await page.keyboard.press('ArrowDown');
    await page.waitForTimeout(200);
    await page.keyboard.press('ArrowDown');
    await page.waitForTimeout(200);
    await page.keyboard.press('ArrowDown');
    await page.waitForTimeout(200);
    await page.keyboard.press('Enter');
    await page.waitForTimeout(1000);
    
    // Check what was selected
    const newValue = await page.evaluate(() => {
      const select = document.querySelector('select[name="db_type"]');
      return select ? select.value : null;
    });
    console.log('After keyboard selection:', newValue);
    
    await page.screenshot({ path: '/tmp/gitea-after-keyboard.png' });
    
    // If that didn't work, try Method 2: JavaScript injection
    if (newValue !== 'SQLite3') {
      console.log('\nMethod 2: Using JavaScript to set value...');
      await page.evaluate(() => {
        const select = document.querySelector('select[name="db_type"]');
        if (select) {
          select.value = 'SQLite3';
          // Trigger change event
          const event = new Event('change', { bubbles: true });
          select.dispatchEvent(event);
        }
      });
      await page.waitForTimeout(1000);
      
      const jsValue = await page.evaluate(() => {
        const select = document.querySelector('select[name="db_type"]');
        return select ? select.value : null;
      });
      console.log('After JavaScript:', jsValue);
      
      await page.screenshot({ path: '/tmp/gitea-after-js.png' });
    }
    
    // Method 3: Try using page.selectOption with exact value
    console.log('\nMethod 3: Using page.selectOption with exact match...');
    await page.selectOption('select[name="db_type"]', 'SQLite3');
    await page.waitForTimeout(1000);
    
    const finalValue = await page.evaluate(() => {
      const select = document.querySelector('select[name="db_type"]');
      return {
        value: select ? select.value : null,
        text: select ? select.options[select.selectedIndex].text : null
      };
    });
    console.log('Final selection:', finalValue);
    
    await page.screenshot({ path: '/tmp/gitea-final.png' });
    
    // Now check if the form fields changed (SQLite3 should show fewer fields)
    const sqlitePathField = await page.$('input[name="db_path"]');
    if (sqlitePathField) {
      console.log('\n✓ SQLite3 path field found - selection worked!');
      const pathValue = await sqlitePathField.inputValue();
      console.log('SQLite path:', pathValue);
    } else {
      console.log('\n✗ SQLite3 path field NOT found - still in MySQL mode');
    }
    
  } catch (error) {
    console.error('Error:', error.message);
  } finally {
    await browser.close();
    console.log('\nDebug completed.');
  }
})();
