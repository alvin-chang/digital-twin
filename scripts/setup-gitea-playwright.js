#!/usr/bin/env node
/**
 * Gitea Setup Automation using Playwright
 */

const { chromium } = require('playwright');

(async () => {
  console.log('Starting Gitea setup automation...');
  
  const browser = await chromium.launch({ 
    headless: false,
    slowMo: 300 
  });
  
  const context = await browser.newContext();
  const page = await context.newPage();
  
  try {
    // Navigate to Gitea install page
    console.log('Navigating to http://localhost:3000...');
    await page.goto('http://localhost:3000', { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    
    console.log('Filling in Gitea installation form...');
    
    // Select SQLite3 database
    console.log('Selecting SQLite3 database...');
    await page.click('.ui.selection.database.type.dropdown');
    await page.waitForTimeout(500);
    await page.click('[data-value="sqlite3"]');
    await page.waitForTimeout(1000);
    
    const dbValue = await page.$eval('input[name="db_type"]', el => el.value);
    console.log('✓ Database type selected:', dbValue);
    
    if (dbValue !== 'sqlite3') {
      throw new Error(`Failed to select SQLite3, got: ${dbValue}`);
    }
    
    await page.waitForSelector('input[name="db_path"]', { timeout: 5000 });
    console.log('✓ SQLite3 mode confirmed');
    
    // Fill form fields
    await page.fill('input[name="app_name"]', 'OpenClaw Gitea');
    console.log('✓ Site title filled');
    
    await page.fill('input[name="repo_root_path"]', '/Users/alfie/gitea/data/gitea-repositories');
    console.log('✓ Repository root path set');
    
    await page.fill('input[name="lfs_root_path"]', '/Users/alfie/gitea/data/lfs');
    console.log('✓ LFS root path set');
    
    await page.fill('input[name="domain"]', 'localhost');
    console.log('✓ Domain set');
    
    await page.fill('input[name="http_port"]', '3000');
    console.log('✓ HTTP port set');
    
    await page.fill('input[name="app_url"]', 'http://localhost:3000/');
    console.log('✓ App URL set');
    
    await page.fill('input[name="log_root_path"]', '/Users/alfie/gitea/log');
    console.log('✓ Log root path set');
    
    // Scroll down and expand Administrator Account Settings
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.waitForTimeout(1000);
    
    console.log('Expanding Administrator Account Settings...');
    await page.click('details summary:has-text("Administrator Account Settings")');
    await page.waitForTimeout(500);
    
    // Admin Account Settings
    console.log('Filling admin account settings...');
    await page.fill('input[name="admin_name"]', 'alfie');
    await page.fill('input[name="admin_passwd"]', 'openclaw123');
    await page.fill('input[name="admin_confirm_passwd"]', 'openclaw123');
    await page.fill('input[name="admin_email"]', 'alfie@openclaw.local');
    console.log('✓ Admin credentials filled');
    
    // Scroll down to see the Install Gitea button
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.waitForTimeout(500);
    
    // Take screenshot before submitting
    await page.screenshot({ path: '/tmp/gitea-form-filled.png' });
    console.log('Form screenshot saved');
    
    // Click Install Gitea button - use text-based selector
    console.log('Clicking Install Gitea button...');
    const installButton = await page.$('button:has-text("Install Gitea")');
    if (installButton) {
      await installButton.click();
    } else {
      // Fallback: try finding by class or generic button
      const buttons = await page.$$('button');
      for (const btn of buttons) {
        const text = await btn.textContent();
        if (text && text.includes('Install')) {
          await btn.click();
          break;
        }
      }
    }
    
    // Wait for installation
    console.log('Waiting for installation (up to 3 minutes)...');
    try {
      await page.waitForNavigation({ timeout: 180000 });
    } catch (e) {
      console.log('Navigation timeout, checking state...');
    }
    
    const url = page.url();
    console.log(`Current URL: ${url}`);
    
    // Check for errors
    const errorMsg = await page.$('.flash-error, .ui.negative.message');
    if (errorMsg) {
      const errorText = await errorMsg.textContent();
      console.error('✗ Error:', errorText);
      await page.screenshot({ path: '/tmp/gitea-error.png' });
      return;
    }
    
    // Check for success
    if (url.includes('/user/login') || url === 'http://localhost:3000/' || url === 'http://localhost:3000') {
      console.log('✓ Gitea installation completed successfully!');
      await page.screenshot({ path: '/tmp/gitea-installed.png' });
      
      // Login
      console.log('\nLogging in as alfie...');
      await page.fill('input[name="user_name"]', 'alfie');
      await page.fill('input[name="password"]', 'openclaw123');
      await page.click('button[type="submit"]');
      
      await page.waitForNavigation({ timeout: 30000 });
      console.log('✓ Logged in');
      
      // Create repository
      console.log('\nCreating repository "openclaw-orchestrator"...');
      await page.goto('http://localhost:3000/repo/create');
      await page.waitForLoadState('networkidle');
      
      await page.fill('input[name="repo_name"]', 'openclaw-orchestrator');
      await page.fill('textarea[name="description"]', 'OpenClaw Digital Twin System - Google Takeout to Persona Chatbot');
      
      // Make public
      const privateCheckbox = await page.$('input[name="private"]');
      if (privateCheckbox) {
        const isChecked = await privateCheckbox.isChecked();
        if (isChecked) await privateCheckbox.click();
      }
      
      // Initialize with README
      const autoInitCheckbox = await page.$('input[name="auto_init"]');
      if (autoInitCheckbox) await autoInitCheckbox.check();
      
      await page.click('button[type="submit"]');
      await page.waitForNavigation({ timeout: 30000 });
      
      const repoUrl = page.url();
      if (repoUrl.includes('/alfie/openclaw-orchestrator')) {
        console.log('✓ Repository created successfully!');
        console.log(`Repository URL: ${repoUrl}`);
        await page.screenshot({ path: '/tmp/gitea-repo-created.png' });
      }
    } else {
      console.log('Unexpected URL:', url);
      await page.screenshot({ path: '/tmp/gitea-unexpected.png' });
    }
    
  } catch (error) {
    console.error('Error during setup:', error.message);
    await page.screenshot({ path: '/tmp/gitea-error.png' });
  } finally {
    await browser.close();
    console.log('\nSetup script completed.');
  }
})();
