#!/usr/bin/env node
const { chromium } = require('playwright');
const { execSync } = require('child_process');

(async () => {
  const browser = await chromium.launch({ headless: false, slowMo: 100 });
  const page = await browser.newPage();
  
  try {
    // Go directly to login page
    console.log('Opening login page...');
    await page.goto('http://localhost:3000/user/login', { waitUntil: 'networkidle' });
    
    // Login
    console.log('Logging in...');
    await page.fill('input[name="user_name"]', 'alfie');
    await page.fill('input[name="password"]', 'openclaw123');
    await page.click('button[type="submit"]');
    
    await page.waitForNavigation({ timeout: 30000 });
    console.log('✓ Logged in');
    
    // Create repository
    console.log('Creating repository...');
    await page.goto('http://localhost:3000/repo/create');
    await page.waitForLoadState('networkidle');
    
    await page.fill('input[name="repo_name"]', 'openclaw-orchestrator');
    await page.fill('textarea[name="description"]', 'Digital Twin System');
    
    const privateBox = await page.$('input[name="private"]');
    if (privateBox) {
      const checked = await privateBox.isChecked();
      if (checked) await privateBox.click();
    }
    
    const autoInit = await page.$('input[name="auto_init"]');
    if (autoInit) await autoInit.check();
    
    await page.click('button[type="submit"]');
    await page.waitForNavigation({ timeout: 30000 });
    
    console.log('✓ Repository created:', page.url());
    await page.screenshot({ path: '/tmp/gitea-done.png' });
    
    // Push code via git
    console.log('\nPushing code...');
    try {
      execSync('git remote add gitea http://alfie:openclaw123@localhost:3000/alfie/openclaw-orchestrator.git 2>/dev/null || true', {
        cwd: '/Users/alfie/.openclaw/workspace-orchestrator'
      });
      execSync('git push -u gitea main --force', {
        cwd: '/Users/alfie/.openclaw/workspace-orchestrator',
        stdio: 'inherit'
      });
      console.log('✓ Code pushed!');
    } catch (e) {
      console.error('Git push failed:', e.message);
    }
    
  } catch (error) {
    console.error('Error:', error.message);
  } finally {
    await browser.close();
  }
})();
