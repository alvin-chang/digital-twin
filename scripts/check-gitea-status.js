#!/usr/bin/env node
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();
  
  try {
    // Navigate and check status
    await page.goto('http://localhost:3000', { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    
    const url = page.url();
    console.log('Current URL:', url);
    
    // Take screenshot
    await page.screenshot({ path: '/tmp/gitea-current-state.png' });
    console.log('Screenshot saved to /tmp/gitea-current-state.png');
    
    // Check for error messages
    const bodyText = await page.evaluate(() => document.body.innerText);
    if (bodyText.includes('Error') || bodyText.includes('error')) {
      console.log('Error text found on page');
    }
    
    // If still on install page, click Install Gitea again
    if (url === 'http://localhost:3000/' || url === 'http://localhost:3000/install') {
      console.log('Still on install page, checking for Install button...');
      const installBtn = await page.$('button:has-text("Install Gitea")');
      if (installBtn) {
        console.log('Install button found, clicking it...');
        await installBtn.click();
        
        // Wait longer this time
        console.log('Waiting 3 minutes for installation...');
        await page.waitForTimeout(180000);
        
        await page.screenshot({ path: '/tmp/gitea-after-wait.png' });
        console.log('New screenshot saved');
        
        console.log('Final URL:', page.url());
      }
    }
    
  } catch (error) {
    console.error('Error:', error.message);
  } finally {
    await browser.close();
  }
})();
